"""Select retained base packages and user requests for a fresh environment."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

from conda import CondaError
from conda.exceptions import CondaValueError
from conda.models.dist import dist_str_to_quad
from conda.models.match_spec import MatchSpec
from conda.models.prefix_graph import PrefixGraph

if TYPE_CHECKING:
    from collections.abc import Collection, Iterable, Mapping

    from conda.history import History
    from conda.models.records import PackageRecord, PrefixRecord


@dataclass(frozen=True)
class MigrationPlan:
    base_names: frozenset[str]
    requested_specs: tuple[MatchSpec, ...]


def user_requested_specs(
    history: History, installer_specs: Collection[MatchSpec]
) -> dict[str, MatchSpec]:
    """Keep later user requests when history starts with the installer snapshot."""
    requested = history.get_requested_specs_map()
    if not installer_specs:
        return requested
    entries = history.parse()
    if not entries or not any(history.com_pat.match(line) for line in entries[0][2]):
        return requested
    requests = history.get_user_requests()
    first = requests[0]
    # Constructor omits the native version marker. Its presence protects requests
    # recorded by conda after an earlier history file was lost.
    if (
        "conda_version" in first
        or first.get("unlink_dists")
        or set(first.get("link_dists", ())) != entries[0][1]
    ):
        return requested
    expected = {
        tuple(spec.get_exact_value(field) for field in ("name", "version", "build"))
        for spec in installer_specs
    }
    if any(None in identity for identity in expected):
        return requested
    try:
        installed = {dist_str_to_quad(value[1:])[:3] for value in entries[0][1]}
    except ValueError:
        return requested
    if installed != expected:
        return requested

    # Native history supplies the final constraints, including solver neutering.
    # Only later explicit requests establish which packages belong to the user.
    names: set[str] = set()
    for request in requests[1:]:
        names.difference_update(
            MatchSpec(value).name for value in request.get("remove_specs", ())
        )
        names.update(MatchSpec(value).name for value in request.get("update_specs", ()))
    return {name: spec for name, spec in requested.items() if name in names}


def plan_migration(
    records: Iterable[PrefixRecord],
    *,
    plugin_names: Collection[str],
    requested_specs: Mapping[str, MatchSpec],
    base_roots: Collection[str],
    installer_names: Collection[str] = (),
    virtual_records: Iterable[PackageRecord] = (),
) -> MigrationPlan:
    """Select base's dependency closure and requests for a native destination solve.

    Management packages and their dependencies remain in base. Their exclusive
    dependencies are not destination requests unless requested independently.
    Installer packages and their dependencies are also excluded from inference.
    Missing history is filled from top-level user packages, including applications
    that depend on management packages. The caller must solve and check these
    requests before modifying either environment. No records are modified here.
    """
    records = tuple(records)
    virtual_records = tuple(virtual_records)
    for group in (records, virtual_records):
        seen = set()
        for record in group:
            if record.name in seen:
                raise CondaValueError(f"Duplicate installed package: {record.name}")
            seen.add(record.name)

    installed = {record.name: record for record in records}
    available = {record.name: record for record in virtual_records}
    available.update(installed)
    for name, record in installed.items():
        for required, values in ((True, record.depends), (False, record.constrains)):
            for value in values:
                try:
                    spec = MatchSpec(value)
                except (CondaError, ValueError, TypeError) as exc:
                    raise CondaValueError(
                        f"Invalid dependency metadata for {name}"
                    ) from exc
                if not spec.get_exact_value("name"):
                    raise CondaValueError(
                        f"Dependency without an exact package name for {name}"
                    )
                dependency = available.get(spec.name)
                if dependency is None and not required:
                    continue
                if dependency is None or not spec.match(dependency):
                    kind = "dependency" if required else "constraint"
                    raise CondaValueError(
                        f"Unsatisfied installed {kind} for {name}: {spec.name}"
                    )

    graph = PrefixGraph(records)
    # Compute each package's dependency closure once, then use these sets for every
    # selection below, including requested-history roots.
    dependencies = {
        record.name: {record.name}
        | {parent.name for parent in graph.all_ancestors(record)}
        for record in records
    }
    names = frozenset(installed)
    management = names.intersection({"conda", "conda-self", *plugin_names})
    management_dependencies = {
        dependency for name in management for dependency in dependencies[name]
    }
    installer = names.intersection(installer_names)
    installer_dependencies = {
        dependency for name in installer for dependency in dependencies[name]
    }
    base = frozenset(
        dependency
        for name in management | installer | names.intersection(base_roots)
        for dependency in dependencies[name]
    )
    user_names = names - management_dependencies - installer_dependencies
    original_names = names.intersection(requested_specs) - management

    # Fill missing history from top-level user packages. Explicit requests stay
    # independent, and an otherwise unrequested cycle keeps its first name.
    inferred = set(user_names) - {
        dependency for name in original_names for dependency in dependencies[name]
    }
    for name in sorted(inferred):
        if name in inferred:
            inferred.difference_update(dependencies[name] - {name})
    roots = original_names | inferred

    # An old request may no longer match the installed version. Preserve its
    # independent-root status without reintroducing the obsolete constraint.
    requested = []
    for name in sorted(roots):
        spec = requested_specs.get(name, MatchSpec(name))
        requested.append(spec if spec.match(installed[name]) else MatchSpec(name))

    return MigrationPlan(
        base_names=base,
        requested_specs=tuple(requested),
    )

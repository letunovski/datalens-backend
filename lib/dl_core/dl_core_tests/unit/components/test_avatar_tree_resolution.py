from unittest.mock import Mock

import pytest

from dl_constants import (
    BinaryJoinOperator,
    ManagedBy,
)
from dl_core.components.dependencies.factory import ComponentDependencyManagerFactory
from dl_core.exc import UnboundAvatarError
from dl_core.multisource import (
    AvatarRelation,
    BinaryCondition,
    ConditionPartDirect,
    SourceAvatar,
)
from dl_core.us_dataset import Dataset


@pytest.fixture
def avatar_tree_resolver():
    dataset = Dataset(
        us_manager=Mock(),
        data=Dataset.DataModel(
            name="test",
            source_avatars=[
                SourceAvatar(id=avatar_id, source_id=avatar_id, title=avatar_id, is_root=avatar_id == "root")
                for avatar_id in ("root", "child", "leaf", "unbound", "other_unbound")
            ]
            + [
                SourceAvatar(
                    id=avatar_id, source_id=avatar_id, title=avatar_id, is_root=False, managed_by=ManagedBy.feature
                )
                for avatar_id in ("feature", "feature_bound")
            ],
            avatar_relations=[
                AvatarRelation(id="root_child", left_avatar_id="root", right_avatar_id="child"),
                AvatarRelation(id="child_leaf", left_avatar_id="child", right_avatar_id="leaf"),
                AvatarRelation(
                    id="unbound_feature",
                    left_avatar_id="unbound",
                    right_avatar_id="feature",
                    managed_by=ManagedBy.feature,
                    conditions=[
                        BinaryCondition(
                            operator=BinaryJoinOperator.eq,
                            left_part=ConditionPartDirect(source="int_value"),
                            right_part=ConditionPartDirect(source="int_value"),
                        ),
                    ],
                ),
                AvatarRelation(
                    id="child_feature_bound",
                    left_avatar_id="child",
                    right_avatar_id="feature_bound",
                    managed_by=ManagedBy.feature,
                    conditions=[
                        BinaryCondition(
                            operator=BinaryJoinOperator.eq,
                            left_part=ConditionPartDirect(source="int_value"),
                            right_part=ConditionPartDirect(source="int_value"),
                        ),
                    ],
                ),
            ],
        ),
    )
    return ComponentDependencyManagerFactory(dataset=dataset).get_avatar_tree_resolver()


@pytest.mark.parametrize(
    "required_avatar_ids",
    [{"root", "unbound"}, {"unbound", "other_unbound"}, {"root", "feature"}],
)
def test_resolve_unbound_avatars(avatar_tree_resolver, required_avatar_ids):
    with pytest.raises(UnboundAvatarError):
        avatar_tree_resolver.expand_required_avatar_ids(required_avatar_ids=required_avatar_ids)


def test_resolve_single_unbound_avatar(avatar_tree_resolver):
    assert avatar_tree_resolver.expand_required_avatar_ids(required_avatar_ids={"unbound"}) == (
        "unbound",
        {"unbound"},
        set(),
    )


def test_resolve_connected_avatars_with_gap(avatar_tree_resolver):
    assert avatar_tree_resolver.expand_required_avatar_ids(required_avatar_ids={"root", "leaf"}) == (
        "root",
        {"root", "child", "leaf"},
        {"root_child", "child_leaf"},
    )


def test_resolve_connected_feature_avatar(avatar_tree_resolver):
    assert avatar_tree_resolver.expand_required_avatar_ids(required_avatar_ids={"root", "feature_bound"}) == (
        "root",
        {"root", "child", "feature_bound"},
        {"root_child", "child_feature_bound"},
    )

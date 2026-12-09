from dataclasses import replace
from datetime import datetime, timezone

import pytest

from user_registry.domain.models import User
from user_registry.repository import sqlite_repo
from user_registry.repository.sqlite_repo import SQLiteUserRepository


@pytest.fixture
def repo(tmp_path, monkeypatch):
    monkeypatch.setattr(sqlite_repo, "DATA_DIR", tmp_path)

    db_path = tmp_path / "test_users.db"

    return SQLiteUserRepository(db_path=db_path)


@pytest.fixture
def sample_user():
    return User(
        id="test-user-001",
        name="Alan Turing",
        email="alan@example.com",
        password_hash="test_hash",
        password_salt="test_salt",
        is_active=True,
        created_at="2026-01-01T12:00:00Z",
        updated_at="2026-01-01T12:00:00Z",
    )


def test_database_initialization(repo, tmp_path):
    # Arrange
    db_path = tmp_path / "test_users.db"

    # Act
    users = repo.list_all()

    # Assert
    assert db_path.exists()
    assert db_path.is_file()
    assert users == []


def test_create_and_retrieve_user(repo, sample_user):
    # Arrange
    repo.create(sample_user)

    # Act
    retrieved_user = repo.get_by_email(sample_user.email)

    # Assert
    assert retrieved_user is not None
    assert retrieved_user == sample_user


def test_get_by_email_returns_none_for_nonexistent_user(repo):
    # Arrange
    email = "nonexistent@example.com"

    # Act
    retrieved_user = repo.get_by_email(email)

    # Assert
    assert retrieved_user is None


def test_list_all_returns_all_users(repo, sample_user):
    # Arrange
    second_user = replace(
        sample_user,
        id="test-user-002",
        name="Ada Lovelace",
        email="ada@example.com",
    )

    repo.create(sample_user)
    repo.create(second_user)

    # Act
    users = repo.list_all()

    # Assert
    assert isinstance(users, list)
    assert len(users) == 2
    assert sample_user in users
    assert second_user in users


def test_update_user_name(repo, sample_user):
    # Arrange
    new_name = "Alan Mathison Turing"
    repo.create(sample_user)

    # Act
    before_update = datetime.now(timezone.utc).replace(microsecond=0)
    repo.update_name(
        email=sample_user.email,
        new_name=new_name,
    )

    retrieved_user = repo.get_by_email(sample_user.email)
    after_update = datetime.now(timezone.utc).replace(microsecond=0)

    # Assert
    assert retrieved_user is not None
    updated_at = datetime.fromisoformat(retrieved_user.updated_at).replace(
        tzinfo=timezone.utc
    )
    assert before_update <= updated_at <= after_update
    assert retrieved_user.name == new_name
    assert retrieved_user.id == sample_user.id
    assert retrieved_user.email == sample_user.email
    assert retrieved_user.password_hash == sample_user.password_hash
    assert retrieved_user.password_salt == sample_user.password_salt
    assert retrieved_user.is_active == sample_user.is_active
    assert retrieved_user.created_at == sample_user.created_at


@pytest.mark.parametrize(
    "initial_state, expected_state",
    [
        (True, False),
        (False, True),
    ],
    ids=["deactivation", "activation"],
)
def test_set_active_updates_user_status(
    repo, sample_user, initial_state, expected_state
):
    # Arrange
    initial_user = replace(
        sample_user,
        is_active=initial_state,
    )

    repo.create(initial_user)

    # Act
    before_update = datetime.now(timezone.utc).replace(microsecond=0)

    repo.set_active(
        email=initial_user.email,
        is_active=expected_state,
    )

    retrieved_user = repo.get_by_email(initial_user.email)

    after_update = datetime.now(timezone.utc).replace(microsecond=0)

    # Assert
    assert retrieved_user is not None
    assert retrieved_user.is_active is expected_state
    assert retrieved_user.id == initial_user.id
    assert retrieved_user.name == initial_user.name
    assert retrieved_user.email == initial_user.email
    assert retrieved_user.password_hash == initial_user.password_hash
    assert retrieved_user.password_salt == initial_user.password_salt
    assert retrieved_user.created_at == initial_user.created_at

    updated_at = datetime.fromisoformat(retrieved_user.updated_at).replace(
        tzinfo=timezone.utc
    )

    assert before_update <= updated_at <= after_update


def test_persistence_across_repository_instances(repo, sample_user, tmp_path):
    # Arrange
    repo.create(sample_user)
    db_path = tmp_path / "test_users.db"

    # Act
    new_repo = SQLiteUserRepository(db_path=db_path)
    retrieved_user = new_repo.get_by_email(sample_user.email)

    # Assert
    assert new_repo is not repo
    assert retrieved_user is not None
    assert retrieved_user == sample_user

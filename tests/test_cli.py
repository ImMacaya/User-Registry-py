import pytest
from typer.testing import CliRunner

from user_registry.presentation import cli
from user_registry.repository import sqlite_repo
from user_registry.repository.sqlite_repo import SQLiteUserRepository
from user_registry.service.user_service import UserService


@pytest.fixture
def repo(tmp_path, monkeypatch):
    monkeypatch.setattr(sqlite_repo, "DATA_DIR", tmp_path)

    db_path = tmp_path / "test_users.db"

    return SQLiteUserRepository(db_path=db_path)


@pytest.fixture
def runner(repo, monkeypatch):
    monkeypatch.setattr(
        cli,
        "_service",
        lambda: UserService(repo),
    )

    return CliRunner()


def test_cli_help(runner):
    # Arrange
    expected_commands = [
        "create",
        "list",
        "show",
        "update",
        "activate",
        "deactivate",
        "login",
    ]

    # Act
    result = runner.invoke(cli.app, ["--help"])

    # Assert
    assert result.exit_code == 0

    output_words = result.output.split()

    for command in expected_commands:
        assert command in output_words, f"Missing command: {command}"

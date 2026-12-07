import pytest
from task_tracker.main_cli import create_parser, validate_update_parameters
from datetime import datetime, timezone
from task_tracker.models import ValidStatuses, NOT_SET

FUTURE_DUE_AT = datetime(2030, 1, 2, 3, 45, tzinfo=timezone.utc)

@pytest.mark.parametrize(
    ("argv", "expected_due_at"),
    [
        (
            ["add", "Task description"],
            None,
        ),
        (
            [
                "add",
                "Task description",
                "--deadline",
                FUTURE_DUE_AT.isoformat(),
            ],
            FUTURE_DUE_AT.isoformat(),
        ),
    ],
)
def test_parser_parses_add_command(argv, expected_due_at: str | None):
    parser = create_parser()

    parsed_args = parser.parse_args(argv)

    assert parsed_args.command == "add"
    assert parsed_args.description == "Task description"
    assert parsed_args.due_at == expected_due_at


def test_parser_parses_delete_command():
    parser = create_parser()

    args = parser.parse_args(["delete", "42"])

    assert args.command == "delete"
    assert args.task_id == 42

def test_update_parser_parses_description():
    parser = create_parser()

    args = parser.parse_args(
        [
            "update",
            "42",
            "--description",
            "Learn pytest deeply",
        ]
    )

    assert args.command == "update"
    assert args.task_id == 42
    assert args.description == "Learn pytest deeply"

def test_update_parser_parses_status():
    parser = create_parser()

    args = parser.parse_args(
        [
            "update",
            "42",
            "--status",
            "done",
        ]
    )

    assert args.command == "update"
    assert args.task_id == 42
    assert args.status == ValidStatuses.DONE

def test_update_parser_parses_due_at():
    parser = create_parser()

    args = parser.parse_args(
        [
            "update",
            "42",
            "--deadline",
            "25.09.2036 18:30",
        ]
    )

    assert args.command == "update"
    assert args.task_id == 42
    assert args.due_at == "25.09.2036 18:30"

def test_update_parser_parses_deadline_removal():
    parser = create_parser()

    args = parser.parse_args(
        [
            "update",
            "42",
            "--remove-deadline"
        ]
    )

    assert args.command == "update"
    assert args.task_id == 42
    assert args.due_at == None

def test_update_parser_parses_due_at_as_not_set_if_not_specified():
    parser = create_parser()

    args = parser.parse_args(
        [
            "update",
            "42",
            "--description",
            "New task description"
        ]
    )

    assert args.command == "update"
    assert args.task_id == 42
    assert args.due_at == NOT_SET

def test_update_parser_rejects_both_updating_deadline_and_removing_it(capsys):
    parser = create_parser()

    with pytest.raises(SystemExit) as exc_info:
        args = parser.parse_args(
            [
                "update",
                "42",
                "--remove-deadline",
                "--deadline",
                FUTURE_DUE_AT.isoformat()
            ]
        )

    captured = capsys.readouterr()

    assert exc_info.value.code == 2
    assert "--deadline: not allowed with argument --remove-deadline" in captured.err


def test_update_parser_parses_multiple_args():
    parser = create_parser()

    args = parser.parse_args(
        [
            "update",
            "42",
            "--deadline",
            FUTURE_DUE_AT.isoformat(),
            "--description",
            "New Description",
            "--status",
            "in-progress"
        ]
    )

    assert args.command == "update"
    assert args.task_id == 42
    assert args.description == "New Description"
    assert args.status == ValidStatuses.IN_PROGRESS
    assert args.due_at == FUTURE_DUE_AT.isoformat()


@pytest.mark.parametrize(
    "status",
    [
        "todo",
        "in-progress",
        "done",
    ],
)
def test_parser_parses_list_with_status(status):
    parser = create_parser()

    args = parser.parse_args(["list", status])

    assert args.command == "list"
    assert args.status == status


def test_parser_parses_list_without_status():
    parser = create_parser()

    args = parser.parse_args(["list"])

    assert args.command == "list"
    assert args.status is None


@pytest.mark.parametrize(
    "mark_command",
    [
        "mark-done",
        "mark-in-progress",
    ],
)
def test_parser_parses_mark_commands(mark_command):
    parser = create_parser()

    args = parser.parse_args([mark_command, "42"])

    assert args.command == mark_command
    assert args.task_id == 42


def test_parser_displays_help(capsys):
    parser = create_parser()

    with pytest.raises(SystemExit) as exc_info:
        parser.parse_args(["--help"])
    captured = capsys.readouterr()

    assert exc_info.value.code == 0
    assert "Task Tracker CLI" in captured.out


def test_parser_rejects_unknown_command(capsys):
    parser = create_parser()

    with pytest.raises(SystemExit) as exc_info:
        parser.parse_args(["banana"])
    captured = capsys.readouterr()

    assert exc_info.value.code == 2
    assert "invalid choice" in captured.err


def test_parser_rejects_missing_command(capsys):
    parser = create_parser()

    with pytest.raises(SystemExit) as exc_info:
        parser.parse_args([])
    captured = capsys.readouterr()

    assert exc_info.value.code == 2
    assert "required: command" in captured.err


@pytest.mark.parametrize(
    "cli_args",
    [
        ["delete", "banana"],
        ["update", "banana", "description"],
        ["mark-done", "banana"],
        ["mark-in-progress", "banana"],
    ],
)
def test_parser_rejects_non_integer_task_id(capsys, cli_args):
    parser = create_parser()

    with pytest.raises(SystemExit) as exc_info:
        parser.parse_args(cli_args)
    captured = capsys.readouterr()

    assert exc_info.value.code == 2
    assert "invalid int value" in captured.err


@pytest.mark.parametrize(
    "cli_args",
    [
        ["delete"],
        ["update"],
        ["mark-done"],
        ["mark-in-progress"],
    ],
)
def test_parser_rejects_missing_task_id(capsys, cli_args):
    parser = create_parser()

    with pytest.raises(SystemExit) as exc_info:
        parser.parse_args(cli_args)
    captured = capsys.readouterr()

    assert exc_info.value.code == 2
    assert "task_id" in captured.err


def test_parser_rejects_missing_description_for_add(capsys):
    parser = create_parser()

    with pytest.raises(SystemExit) as exc_info:
        parser.parse_args(["add"])
    captured = capsys.readouterr()

    assert exc_info.value.code == 2
    assert "following arguments are required: description" in captured.err


def test_validate_update_parameters_rejects_update_with_zero_arguments(capsys):
    parser = create_parser()
    args = parser.parse_args(["update", "42"])

    with pytest.raises(SystemExit) as exc_info:
        validate_update_parameters(args, parser)
        
    captured = capsys.readouterr()

    assert exc_info.value.code == 2
    assert "error: at least one update argument is required" in captured.err


def test_parser_rejects_status_not_in_choices(capsys):
    parser = create_parser()

    with pytest.raises(SystemExit) as exc_info:
        parser.parse_args(["list", "banana"])
    captured = capsys.readouterr()

    assert exc_info.value.code == 2
    assert "invalid choice" in captured.err

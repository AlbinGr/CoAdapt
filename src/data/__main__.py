"""Prepare exam data, inspect contracts, and grade one configured answer."""

import argparse
import json
from collections import Counter
from pathlib import Path

import yaml

from .access import DatasetView, read_source
from .grading import GradeBook, read_grades
from .models import DatasetContent
from .prompts import GradeProposal, GradingContext


def main() -> None:
    """Dispatch the selected data or grading command."""

    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    inspect = commands.add_parser("inspect", help="Show an exam and counts by question.")
    inspect.add_argument("source", type=Path, help="Path to an exam_jsonl_v1 source.json.")
    inspect.add_argument("--question", metavar="ID", help="Only show this question.")
    inspect.add_argument("--grades", type=Path, help="Optionally validate a separate, authorized grade book.")
    inspect.add_argument("--format", choices=("table", "json"), default="table")
    schema_models = {
        "dataset": DatasetContent,
        "grades": GradeBook,
        "grading-context": GradingContext,
        "grade-output": GradeProposal,
    }
    schema = commands.add_parser("schema", help="Print JSON Schema for the requested record.")
    schema.add_argument("record", choices=tuple(schema_models))
    request_args = argparse.ArgumentParser(add_help=False)
    request_args.add_argument(
        "--config", type=Path, default=Path("src/data/configs/base_config.yaml"),
        help="Grading YAML file. Defaults to the JorGPT English baseline.",
    )
    request_args.add_argument(
        "--set", dest="overrides", action="append", default=[], metavar="KEY=VALUE",
        help="Override a setting with a YAML value. Dotted keys select nested fields. Repeat as needed.",
    )
    commands.add_parser("grading-request", parents=[request_args], help="Render one grading request locally.")
    grade = commands.add_parser("grade", parents=[request_args], help="Submit one request and print its grade proposal.")
    grade.add_argument("--inference-config", required=True, type=Path, help="Path to the model profile YAML.")
    grade.add_argument(
        "--inference-set", action="append", default=[], metavar="KEY=VALUE",
        help="Override a model profile setting. Repeat as needed.",
    )
    process = commands.add_parser("process", help="Convert pinned releases to local exam drafts.")
    process.add_argument("datasets", nargs="*", metavar="DATASET",
                         help="Default: all present raw datasets. Opt-in archives require explicit IDs.")
    process.add_argument("--raw-root", type=Path, default=Path("datasets/raw"))
    process.add_argument("--archive-root", type=Path, help="Opt-in archive directory (default: sibling of raw root).")
    process.add_argument("--output-root", type=Path, default=Path("datasets/processed"))
    args = parser.parse_args()

    if args.command == "schema":
        model = schema_models[args.record]
        # The grading context publishes the wire key "global". Exam schemas use canonical names.
        print(json.dumps(model.model_json_schema(by_alias=args.record == "grading-context"), indent=2))
        return

    try:
        if args.command in {"grade", "grading-request"}:
            from .prompt_config import load_grading_request

            config, context, messages = load_grading_request(args.config, args.overrides)
            if args.command == "grade":
                from assistant.grading import create_grader
                from inference.config import load_inference_config
                from inference.models import create_chat_model

                settings = load_inference_config(args.inference_config, args.inference_set)
                grader = create_grader(create_chat_model(settings))
                try:
                    proposal = grader.invoke({"context": context, "messages": messages})
                except ValueError:
                    raise
                except Exception as error:
                    parser.exit(1, f"Error: {settings.backend} inference failed ({type(error).__name__})\n")
                print(proposal.model_dump_json(indent=2))
                return
            print(json.dumps({
                "config": config.model_dump(mode="json"),
                "context": context.model_dump(mode="json", exclude_defaults=True),
                "messages": messages,
            }, indent=2, ensure_ascii=False, allow_nan=False))
            return
        if args.command == "process":
            from .processing import process_available

            for result in process_available(
                Path("datasets"), args.raw_root, args.output_root, args.datasets, archive_root=args.archive_root,
            ):
                print(f"{result.dataset.dataset_id}: {result.questions} questions, {result.answers} answers -> "
                      f"{result.directory}")
            return
        content = read_source(args.source)
        rows = DatasetView(content).question_rows(args.question)
        book = read_grades(args.grades, content) if args.grades else None
    except (OSError, ValueError, KeyError, yaml.YAMLError) as error:
        parser.exit(1, f"Error: {error}\n")

    # No archive was supplied is different from a supplied archive with no grades.
    grade_counts = Counter(grade.question_id for grade in book.grades) if book is not None else None
    report = [
        {**row, "grades": grade_counts[row["question_id"]] if grade_counts is not None else None}
        for row in rows
    ]
    if args.format == "json":
        print(json.dumps({
            "dataset": content.dataset.model_dump(),
            "exam_id": content.exam.exam_id,
            "name": content.exam.name,
            "questions": report,
        }, indent=2))
    else:
        print(f"{content.exam.name} ({content.exam.exam_id}) | "
              f"{content.dataset.dataset_id} @ {content.dataset.version}")
        columns = list(report[0])
        values = [[str(row[column]) if row[column] is not None else "-" for column in columns] for row in report]
        widths = [max(len(cell) for cell in column) for column in zip(columns, *values)]
        for line in (columns, *values):
            print("  ".join(cell.ljust(width) for cell, width in zip(line, widths)).rstrip())


if __name__ == "__main__":
    main()

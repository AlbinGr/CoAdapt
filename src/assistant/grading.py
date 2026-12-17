"""Run one grading call and validate its result against the request."""

from typing import TypedDict

from langchain_core.language_models import BaseChatModel, LanguageModelInput
from langchain_core.messages import BaseMessage
from langchain_core.runnables import Runnable, RunnableConfig, RunnableLambda
from pydantic import ValidationError

from data.prompts import GradeProposal, GradingContext


class GradingRequest(TypedDict):
    context: GradingContext
    messages: LanguageModelInput


def _parse_grade(message: BaseMessage, context: GradingContext) -> GradeProposal:
    metadata = message.response_metadata
    if "length" in (metadata.get("finish_reason"), metadata.get("done_reason")):
        raise ValueError("The model reached its output limit before finishing the grade")
    try:
        proposal = GradeProposal.model_validate_json(message.text)
    except ValidationError:
        raise ValueError("The model response did not match the grade proposal schema") from None
    proposal.validate_for(context)
    return proposal


def create_grader(model: BaseChatModel) -> Runnable[GradingRequest, GradeProposal]:
    """Build a grading Runnable around the supplied chat client."""

    def grade(request: GradingRequest, config: RunnableConfig) -> GradeProposal:
        return _parse_grade(model.invoke(request["messages"], config=config), request["context"])

    async def agrade(request: GradingRequest, config: RunnableConfig) -> GradeProposal:
        return _parse_grade(await model.ainvoke(request["messages"], config=config), request["context"])

    return RunnableLambda(grade, afunc=agrade, name="grade_answer")

from langchain_core.messages import AIMessage
from langchain_core.runnables import RunnableLambda


def fake_chat_model(replies, calls=None):
    """A stand-in for ChatGroq. `replies` maps a marker found in the prompt to the text to return."""
    def _call(prompt_value):
        text = prompt_value.to_string()
        if calls is not None:
            calls.append(text)
        for marker, content in replies.items():
            if marker in text:
                return AIMessage(content=content)
        return AIMessage(content="")
    return RunnableLambda(_call)

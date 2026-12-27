"""The exact text each model sees. One place, so it can never differ between two models by accident.

plain = the prompt that ships with Olmo-3.1-7B-RL-Zero-Code. Our main comparison uses it for BOTH models.
think = the prompt that ships with the older Olmo-3-7B-RL-Zero-Code. Only for the repeat study later.
"""

# The think prompt says nothing about code blocks, so it needs this line. It is copied from the public training questions.
ENDING = (
    "\n\nWrite Python code to solve the problem. Present the code in \n"
    "```python\nYour code\n```\nat the end."
)

SYSTEM = (
    "You are OLMo, a helpful function-calling AI assistant built by Ai2. "
    "Your date cutoff is November 2024, and your model weights are available at "
    "https://huggingface.co/allenai. You do not currently have access to any functions. "
    "<functions></functions>"
)


def think(question):
    return (
        f"<|im_start|>system\n{SYSTEM}<|im_end|>\n"
        f"<|im_start|>user\n{question}{ENDING}<|im_end|>\n"
        "<|im_start|>assistant\n<think>"
    )


def plain(question):
    return (
        "Solve the following code problem step by step. The last part of your response should be "
        "the solution to the problem in form ```\npython\nCODE\n``` where CODE is the solution for the problem."
        f"\n\n{question}\n"
        "Remember to put your solution inside the ```\npython\nCODE\n``` tags"
    )


STYLES = {"plain": plain, "think": think}

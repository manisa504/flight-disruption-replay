"""Map FAA model names to a model group. Swaps stay inside one group."""
import re

RULES = [
    (r"^717-", "Boeing 717-200"),
    (r"^737-7$", "Boeing 737 MAX 7"),
    (r"^737-8$", "Boeing 737 MAX 8"),
    (r"^737-9$", "Boeing 737 MAX 9"),
    (r"^737-7\w\w", "Boeing 737-700"),
    (r"^737-8\w\w", "Boeing 737-800"),
    (r"^737-9\w\wER$", "Boeing 737-900ER"),
    (r"^737-9\w\w$", "Boeing 737-900"),
    (r"^757-2", "Boeing 757-200"),
    (r"^757-3", "Boeing 757-300"),
    (r"^767-3", "Boeing 767-300"),
    (r"^767-4", "Boeing 767-400"),
    (r"^777-2", "Boeing 777-200"),
    (r"^777-3", "Boeing 777-300"),
    (r"^787-(8|9|10)$", r"Boeing 787-\1"),
    (r"^A(319|320|321)-2[57]\d", r"Airbus A\1neo"),
    (r"^A(319|320|321)-[12]\d\d", r"Airbus A\1ceo"),
    (r"^A330-2", "Airbus A330-200"),
    (r"^A330-3", "Airbus A330-300"),
    (r"^A330-9", "Airbus A330-900"),
    (r"^A350-9", "Airbus A350-900"),
    (r"^BD-500-1A10", "Airbus A220-100"),
    (r"^BD-500-1A11", "Airbus A220-300"),
]


def model_group(model):
    """Return the model group, or the FAA model name itself when no rule applies."""
    if not model:
        return None
    for pattern, group in RULES:
        match = re.match(pattern, model)
        if match:
            return match.expand(group)
    return model

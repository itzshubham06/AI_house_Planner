import json

def load_vastu_rule():

    with open(
        "knowledge_base/vastu_rules.json",
        "r"
    ) as file:

        rules = json.load(file)

    return rules
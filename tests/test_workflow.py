"""The form of the measure workflow offers what the harness has, so that nothing has to be typed that the form could offer."""

from pathlib import Path

import yaml

from airco_harness import dataset, tasks

# YAML 1.1 reads the key on as true.
INPUTS = yaml.safe_load((Path(__file__).parents[1] / ".github" / "workflows" / "measure.yml").read_text(encoding="utf-8"))[True]["workflow_dispatch"]["inputs"]


def test_the_measure_workflow_offers_every_test_set():
    assert INPUTS["testset"]["options"] == dataset.testsets()


def test_the_variants_field_names_every_variant_in_order_and_defaults_to_variant_0():
    names = INPUTS["variants"]["description"].split(": ", 1)[1].split(", ")
    assert (names, INPUTS["variants"]["default"]) == (list(tasks.VARIANTS), "0")

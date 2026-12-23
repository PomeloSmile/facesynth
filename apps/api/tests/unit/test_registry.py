import pytest
from facesynth.dataset.registry import (
    ETHNICITY_ASIAN,
    ETHNICITY_NON_ASIAN,
    ETHNICITY_UNSPECIFIED,
    REGISTRY,
    get_spec,
    list_specs,
    normalize_ethnicity,
)


def test_asian_sources_are_registered_with_licenses_and_presets():
    for key in (
        "synthfaces",
        "rfw",
        "casia_facev5",
        "casia_facev5_hf",
        "lfw",
        "att_orl",
        "att_orl",
        "casia_webface",
        "asian_celeb",
        "digiface",
    ):
        spec = get_spec(key)
        assert spec.url.startswith("http")
        assert spec.license
        assert spec.citation
        assert spec.layout
        assert spec.presets, key

    synthfaces = get_spec("synthfaces")
    assert synthfaces.kind == "synthetic"
    assert synthfaces.real_faces is False
    assert "East Asian" in synthfaces.ethnicity_labels
    assert "synthfaces-asian-1200" in synthfaces.presets
    preset = synthfaces.presets["synthfaces-asian-1200"]
    assert preset["n_known"] == 100 and preset["n_unknown"] == 20
    assert preset["images_per_identity"] == 10
    single_shard = synthfaces.presets["synthfaces-asian-40"]
    assert single_shard["n_known"] + single_shard["n_unknown"] == 40
    assert single_shard["races"] == ["East Asian", "Southeast Asian"]
    assert synthfaces.presets["synthfaces-mixed-80"]["races"] is None

    for key in (
        "rfw",
        "casia_facev5",
        "casia_facev5_hf",
        "lfw",
        "att_orl",
        "att_orl",
        "casia_webface",
        "asian_celeb",
    ):
        assert get_spec(key).real_faces is True
    assert get_spec("rfw").presets["rfw-asian"]["groups"] == ["Asian"]

    casia_hf = get_spec("casia_facev5_hf")
    assert casia_hf.adapter == "casia_hf_folder"
    assert casia_hf.requires_authorization is True
    assert "JustinLeee/Cleaned_Augmented_CASIA_FaceV5" in casia_hf.url
    assert casia_hf.presets["casia-hf-500"]["n_known"] == 300
    assert casia_hf.presets["casia-hf-500"]["images_per_identity"] == 5

    orl = get_spec("att_orl")
    assert orl.adapter == "identity_folder"
    assert orl.real_faces is True
    assert "400 images" in orl.images
    assert orl.presets["orl-40"] == {
        "n_known": 28,
        "n_unknown": 12,
        "images_per_identity": 10,
        "calib_ratio": 0.70,
    }

    orl = get_spec("att_orl")
    assert orl.adapter == "identity_folder"
    assert orl.real_faces is True
    assert "400 images" in orl.images
    assert orl.presets["orl-40"] == {
        "n_known": 28,
        "n_unknown": 12,
        "images_per_identity": 10,
        "calib_ratio": 0.70,
    }

    lfw = get_spec("lfw")
    assert lfw.adapter == "identity_folder"
    assert lfw.real_faces is True
    assert lfw.presets["lfw-verify-200"]["n_known"] == 200
    assert lfw.presets["lfw-verify-200"]["images_per_identity"] == 2


def test_fairface_is_reference_only_without_adapter():
    spec = get_spec("fairface")
    assert spec.adapter is None
    assert spec.role == "attribute-slice"
    assert spec.license.startswith("CC BY 4.0")


def test_unknown_source_lists_supported_keys():
    with pytest.raises(KeyError, match="supported:"):
        get_spec("no_such_dataset")


def test_list_specs_serialises_supported_flag():
    payload = [spec.to_dict() for spec in list_specs()]
    by_key = {item["key"]: item for item in payload}
    assert by_key["synthfaces"]["supported"] is True
    assert by_key["fairface"]["supported"] is False
    assert set(by_key) == set(REGISTRY)


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("East Asian", ETHNICITY_ASIAN),
        ("Southeast Asian", ETHNICITY_ASIAN),
        ("Indian", ETHNICITY_ASIAN),
        ("Asian", ETHNICITY_ASIAN),
        ("east_asian", ETHNICITY_ASIAN),
        ("White", ETHNICITY_NON_ASIAN),
        ("Black", ETHNICITY_NON_ASIAN),
        ("Latino_Hispanic", ETHNICITY_NON_ASIAN),
        ("Middle Eastern", ETHNICITY_NON_ASIAN),
        ("Caucasian", ETHNICITY_NON_ASIAN),
        ("African", ETHNICITY_NON_ASIAN),
        (None, ETHNICITY_UNSPECIFIED),
        ("", ETHNICITY_UNSPECIFIED),
        ("Unknown", ETHNICITY_UNSPECIFIED),
    ],
)
def test_normalize_ethnicity(raw, expected):
    assert normalize_ethnicity(raw) == expected

"""Catalogue of public datasets supported by FaceSynth.

Two families are registered:

* synthetic, identity-labelled sources (SynthFaces, DigiFace-1M) that are the
  default for coursework because no real person's face is processed;
* real, research-licensed sources (RFW, CASIA-FaceV5, CASIA-WebFace,
  Asian-Celeb) that can only be imported with an explicit
  ``--allow-real-faces`` flag and are meant for external / demographic-slice
  evaluation, never for redistribution.

Facts (counts, licences, links) were checked against the official repositories
and papers in December 2026. Anything not verified is phrased as a note rather
than a number.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any

ETHNICITY_ASIAN = "asian"
ETHNICITY_NON_ASIAN = "non_asian"
ETHNICITY_UNSPECIFIED = "unspecified"

# FairFace-style race names that count as "Asian" in this project.
ASIAN_RACE_NAMES: tuple[str, ...] = (
    "East Asian",
    "Southeast Asian",
    "Indian",
    "Asian",
    # Common spellings found in label files and RFW folder names.
    "east_asian",
    "southeast_asian",
    "indian",
    "asian",
)
NON_ASIAN_RACE_NAMES: tuple[str, ...] = (
    "White",
    "Black",
    "Latino_Hispanic",
    "Middle Eastern",
    "white",
    "black",
    "latino_hispanic",
    "middle_eastern",
    "Caucasian",
    "African",
    "caucasian",
    "african",
)


@dataclass(frozen=True)
class DatasetSpec:
    key: str
    name: str
    kind: str  # "synthetic" | "real"
    role: str  # "synthetic-primary" | "synthetic-asian" | "asian-real-eval" | ...
    adapter: str | None
    identities: str
    images: str
    images_per_identity: str
    ethnicity_labels: str
    license: str
    license_note: str
    url: str
    citation: str
    layout: str
    requires_authorization: bool
    real_faces: bool
    presets: dict[str, dict[str, Any]] = field(default_factory=dict)
    notes: str = ""

    def to_dict(self) -> dict[str, Any]:
        payload = asdict(self)
        payload["supported"] = self.adapter is not None
        return payload


def _synthfaces_presets() -> dict[str, dict[str, Any]]:
    asian_only = ["East Asian", "Southeast Asian"]
    return {
        "synthfaces-asian-mini": {
            "n_known": 8,
            "n_unknown": 4,
            "images_per_identity": 10,
            "calib_ratio": 0.75,
            "races": asian_only,
            "ethnicity_mode": "asian-only",
        },
        "synthfaces-asian-1200": {
            "n_known": 100,
            "n_unknown": 20,
            "images_per_identity": 10,
            "calib_ratio": 0.70,
            "races": asian_only,
            "ethnicity_mode": "asian-only",
        },
        "synthfaces-mixed-1200": {
            "n_known": 100,
            "n_unknown": 20,
            "images_per_identity": 10,
            "calib_ratio": 0.70,
            "races": None,
            "ethnicity_mode": "all",
        },
        # Single-shard presets: one SynthFaces tar (data/train-00000-of-00061.tar, ~1.0 GB)
        # holds ~250 identities of which ~69 are labelled East/Southeast Asian.
        "synthfaces-asian-40": {
            "n_known": 24,
            "n_unknown": 16,
            "images_per_identity": 10,
            "calib_ratio": 0.70,
            "races": asian_only,
            "ethnicity_mode": "asian-only",
        },
        "synthfaces-mixed-80": {
            "n_known": 50,
            "n_unknown": 30,
            "images_per_identity": 10,
            "calib_ratio": 0.70,
            "races": None,
            "ethnicity_mode": "all",
        },
    }


def _twelve_hundred(n_images: int = 12, calib_ratio: float = 0.70) -> dict[str, Any]:
    return {
        "n_known": 100,
        "n_unknown": 20,
        "images_per_identity": n_images,
        "calib_ratio": calib_ratio,
    }


REGISTRY: dict[str, DatasetSpec] = {
    "synthfaces": DatasetSpec(
        key="synthfaces",
        name="SynthFaces (balanced synthetic faces)",
        kind="synthetic",
        role="synthetic-asian-primary",
        adapter="synthfaces_tar",
        identities="15,054 synthetic identities",
        images="150,540 images (10 per identity, 512x512 PNG)",
        images_per_identity="10",
        ethnicity_labels=(
            "per-identity [age, race, gender] in FairFace categories "
            "(East Asian 20,700 / Southeast Asian 21,260 / Indian 18,790 images; "
            "White 25,580 / Black 18,500 / Latino_Hispanic 24,510 / Middle Eastern 21,200)"
        ),
        license="MIT (dataset card on Hugging Face)",
        license_note=(
            "Synthetic faces generated with Arc2Face / Stable Diffusion 1.5; the "
            "generation code and base weights carry their own non-commercial terms, "
            "so keep to coursework / research use and cite the paper."
        ),
        url="https://huggingface.co/datasets/shredder67/synthfaces-faces-balanced",
        citation=(
            "Karpukhin et al., SynthFaces: Balanced Large Scale Human Dataset, "
            "BMVC 2026, arXiv:2610.40119; code github.com/ControlGenAI/SynthFaces"
        ),
        layout=(
            "Hugging Face snapshot directory with labels.jsonl at the root and WebDataset "
            "tar shards in data/*.tar (one sample = <key>.png + <key>.json; 250 identities "
            "per shard)"
        ),
        requires_authorization=False,
        real_faces=False,
        presets=_synthfaces_presets(),
        notes=(
            "Primary Asian-face source for this project: synthetic (no real person), "
            "identity-labelled, 10 images per identity, and race labels that allow an "
            "explicit Asian slice and a non-Asian reference slice."
        ),
    ),
    "digiface": DatasetSpec(
        key="digiface",
        name="DigiFace-1M",
        kind="synthetic",
        role="synthetic-primary",
        adapter="identity_folder",
        identities="110K synthetic identities",
        images="1.22M images",
        images_per_identity="72 (subjects_*_72_imgs) or 5 (subjects_*_5_imgs)",
        ethnicity_labels="none (no ethnicity annotation is published)",
        license="Research Use of Data Agreement v1.0 (non-commercial)",
        license_note="Course/research use only; cite Bae et al., WACV 2023; do not redistribute.",
        url="https://github.com/microsoft/DigiFace1M",
        citation="Bae et al., DigiFace-1M: 1 Million Digital Face Images for Face Recognition, WACV 2023",
        layout="<root>/<identity>/*.png (or *.jpg); identity folder per person",
        requires_authorization=False,
        real_faces=False,
        presets={
            "digiface-1200": _twelve_hundred(12),
            "digiface-mini": {
                "n_known": 8,
                "n_unknown": 4,
                "images_per_identity": 12,
                "calib_ratio": 0.75,
            },
        },
        notes=(
            "Existing synthetic baseline. It has NO ethnicity label, so it cannot be "
            "used as an 'Asian' slice unless you add your own annotation protocol; "
            "its identities are rendered with varied skin tones, hair and accessories."
        ),
    ),
    "rfw": DatasetSpec(
        key="rfw",
        name="RFW (Racial Faces in-the-Wild)",
        kind="real",
        role="asian-real-eval",
        adapter="rfw_dir",
        identities="25K identities; ~3,000 identities per test subset",
        images="625K images; ~6,000 verification pairs per test subset",
        images_per_identity="2 in each test subset",
        ethnicity_labels="four test subsets: Caucasian, African, Asian, Indian",
        license="Non-commercial research use; access must be requested",
        license_note=(
            "Request access from the authors (whdeng.cn/RFW). Real faces: never commit, "
            "redistribute or re-render; evaluation only."
        ),
        url="http://www.whdeng.cn/RFW/testing.html",
        citation=(
            "Wang et al., Racial Faces in-the-Wild: Reducing Racial Bias by Deep "
            "Unsupervised Domain Adaptation (arXiv:1812.00194)"
        ),
        layout=(
            "<root>/test/data/<Group>/<identity>/<image>; <Group> in "
            "{Caucasian, African, Asian, Indian}; optional <Group>_images.txt lists"
        ),
        requires_authorization=True,
        real_faces=True,
        presets={
            "rfw-asian": {
                "groups": ["Asian"],
                "n_known": 600,
                "n_unknown": 0,
                "images_per_identity": 2,
                "calib_ratio": 0.70,
            },
            "rfw-asian-mini": {
                "groups": ["Asian"],
                "n_known": 40,
                "n_unknown": 0,
                "images_per_identity": 2,
                "calib_ratio": 0.75,
            },
            "rfw-four-groups": {
                "groups": ["Asian", "Caucasian", "African", "Indian"],
                "n_known": 600,
                "n_unknown": 0,
                "images_per_identity": 2,
                "calib_ratio": 0.70,
            },
        },
        notes=(
            "The canonical benchmark for racial bias in face verification. Use the Asian "
            "subset for an Asian-only real evaluation and rfw-four-groups to compare "
            "ethnicity slices under one frozen threshold. RFW is designed as a test set; "
            "this project splits its identities 70/30 to reuse the same calibration flow "
            "and documents that deviation in the report."
        ),
    ),
    "casia_facev5_hf": DatasetSpec(
        key="casia_facev5_hf",
        name="Clean & Augmented CASIA-FaceV5 (Hugging Face mirror)",
        kind="real",
        role="asian-real-primary",
        adapter="casia_hf_folder",
        identities="500 identities",
        images="32,500 images (65 per identity: 5 base + 60 aligned/augmented), 112x112 JPG",
        images_per_identity="5 base images used for evaluation (augmented copies excluded)",
        ethnicity_labels="Asian (Chinese) by construction",
        license="Dataset card lists Apache-2.0; derived from CASIA-FaceV5 (CBSR) whose terms are research-only / authorisation-based",
        license_note=(
            "Provenance is the CASIA-FaceV5 protocol: research use, no redistribution. The "
            "Hugging Face uploader (JustinLeee) re-aligned images with RetinaFace and added "
            "flip/rotate/blur/occlusion copies; this project only uses the 5 base images per "
            "identity so augmented copies cannot inflate genuine scores."
        ),
        url="https://huggingface.co/datasets/JustinLeee/Cleaned_Augmented_CASIA_FaceV5",
        citation="Cleaned_Augmented_CASIA_FaceV5 (Hugging Face, 2025); original: CASIA Face Image Database v5.0, CBSR",
        layout=(
            "<root>/<000..499>/<folder>_<0..4>.jpg (base) plus augmented copies such as "
            "<folder>_0_blured.jpg / _flip / _rotated; ~138 MB download"
        ),
        requires_authorization=True,
        real_faces=True,
        presets={
            "casia-hf-500": {
                "n_known": 300,
                "n_unknown": 100,
                "images_per_identity": 5,
                "calib_ratio": 0.70,
            },
            "casia-hf-mini": {
                "n_known": 16,
                "n_unknown": 8,
                "images_per_identity": 5,
                "calib_ratio": 0.75,
            },
        },
        notes=(
            "Most practical REAL Asian dataset for coursework: one ~138 MB Hugging Face "
            "download, 500 identities, already aligned to 112x112, identity-per-folder, and "
            "only 5 base images per identity are selected (augmented copies ignored)."
        ),
    ),
    "casia_facev5": DatasetSpec(
        key="casia_facev5",
        name="CASIA-FaceV5",
        kind="real",
        role="asian-real-eval",
        adapter="identity_folder",
        identities="500 identities",
        images="2,500 images (5 per identity, 640x480 BMP)",
        images_per_identity="5",
        ethnicity_labels="Asian (Chinese) by construction",
        license="Research use; download requires authorisation on the CBSR site",
        license_note=(
            "Register/authorise on cbsr.ia.ac.cn; real faces, evaluation only, no "
            "redistribution. Images are full-scene 640x480 so face cropping is required."
        ),
        url="http://www.cbsr.ia.ac.cn/english/Face%20Databases.asp",
        citation="CASIA Face Image Database Version 5.0, CBSR, Chinese Academy of Sciences",
        layout="<root>/<000..499>/*.bmp (or *.jpg); 5 images per folder",
        requires_authorization=True,
        real_faces=True,
        presets={
            "casia-v5-500": {
                "n_known": 300,
                "n_unknown": 100,
                "images_per_identity": 5,
                "calib_ratio": 0.70,
            },
            "casia-v5-mini": {
                "n_known": 16,
                "n_unknown": 8,
                "images_per_identity": 5,
                "calib_ratio": 0.75,
            },
        },
        notes=(
            "Small, purely Asian real dataset: good for an external validity check that "
            "needs face detection because images are not pre-cropped."
        ),
    ),
    "casia_webface": DatasetSpec(
        key="casia_webface",
        name="CASIA-WebFace",
        kind="real",
        role="asian-real-eval",
        adapter="identity_folder",
        identities="10,575 identities",
        images="494,414 images",
        images_per_identity="varies (1 to 300+)",
        ethnicity_labels="predominantly Asian (Chinese celebrities); no official label",
        license="Research use only; request from the authors / mirrors",
        license_note="Real faces of public figures; evaluation only, never redistribute.",
        url="https://paperswithcode.com/dataset/casia-webface",
        citation="Yi et al., Learning Face Representation from Scratch (arXiv:1411.7923)",
        layout="<root>/<identity>/*.jpg",
        requires_authorization=False,
        real_faces=True,
        presets={"casia-webface-1200": _twelve_hundred(12)},
        notes="Large Asian-dominant training set; only a small sampled subset is used here.",
    ),
    "asian_celeb": DatasetSpec(
        key="asian_celeb",
        name="Asian-Celeb (cleaned MS-Celeb-1M Asian subset)",
        kind="real",
        role="asian-real-eval",
        adapter="identity_folder",
        identities="94K identities",
        images="2.8M images",
        images_per_identity="varies",
        ethnicity_labels="Asian by construction (Asian celebrities)",
        license="Research use; derived from MS-Celeb-1M (withdrawn by Microsoft)",
        license_note=(
            "Privacy-sensitive provenance: MS-Celeb-1M was withdrawn after takedown "
            "requests. Do not use for a new product; for coursework prefer SynthFaces, "
            "CASIA-FaceV5 or RFW-Asian."
        ),
        url="https://github.com/deepinsight/insightface/tree/master/recognition/_datasets_",
        citation="InsightFace dataset list; cleaned Asian subset of MS-Celeb-1M",
        layout="<root>/<identity>/*.jpg (rec format may need extraction first)",
        requires_authorization=True,
        real_faces=True,
        presets={"asian-celeb-1200": _twelve_hundred(12)},
        notes="Registered for completeness and comparison only; not recommended as primary.",
    ),
    "lfw": DatasetSpec(
        key="lfw",
        name="LFW (Labeled Faces in the Wild)",
        kind="real",
        role="real-general-eval",
        adapter="identity_folder",
        identities="5,749 identities (1,680 with 2+ images)",
        images="13,233 images, 250x250 JPG",
        images_per_identity="2-3 for 1,680 identities (mostly 1)",
        ethnicity_labels="none (unlabelled mix, majority Caucasian celebrities/news photos)",
        license="Research use only (images collected from Yahoo News; cite Huang et al., 2007)",
        license_note=(
            "Standard academic evaluation dataset. Do not redistribute or use commercially; "
            "original and funneled archives contain real people, evaluation only."
        ),
        url="https://vis-www.cs.umass.edu/lfw/",
        citation=(
            "Huang et al., Labeled Faces in the Wild: A Database for Studying Face Recognition "
            "in Unconstrained Environments, 2007"
        ),
        layout=(
            "<root>/<Name>/<Name>_0001.jpg from lfw-funneled.tgz (or lfw.tgz); the funneled "
            "archive is the aligned variant recommended for evaluation"
        ),
        requires_authorization=False,
        real_faces=True,
        presets={
            "lfw-verify-200": {
                "n_known": 200,
                "n_unknown": 0,
                "images_per_identity": 2,
                "calib_ratio": 0.70,
            },
            "lfw-mini": {
                "n_known": 24,
                "n_unknown": 0,
                "images_per_identity": 2,
                "calib_ratio": 0.75,
            },
        },
        notes=(
            "Classic real-face verification benchmark; not Asian-labelled, so it is the "
            "real-domain general reference (not an Asian slice). Uses the identity-folder "
            "importer; the 1-image identities are skipped automatically."
        ),
    ),
    "agedb": DatasetSpec(
        key="agedb",
        name="AgeDB (age-invariant face verification)",
        kind="real",
        role="real-general-eval",
        adapter=None,
        identities="568 subjects",
        images="16,488 images, average ~29 per subject, ages 1-101",
        images_per_identity="~29",
        ethnicity_labels="none (celebrities)",
        license="Research use (Imperial College London / iBUG); request via project page",
        license_note="Real faces of celebrities; evaluation only, no redistribution.",
        url="https://ibug.doc.ic.ac.uk/resources/agedb/",
        citation="Moschoglou et al., AgeDB: The First Manually Collected, In-the-Wild Age Database, CVPRW 2017",
        layout="Official archive / OpenDataLab mirror; directory layout must be checked before import",
        requires_authorization=False,
        real_faces=True,
        presets={},
        notes="Registered for reference; adapter not implemented until the archive layout is verified.",
    ),
    "celeba": DatasetSpec(
        key="celeba",
        name="CelebA (CelebFaces Attributes)",
        kind="real",
        role="real-general-eval",
        adapter=None,
        identities="10,177 identities",
        images="202,599 aligned images (178x218), 40 attribute labels",
        images_per_identity="~20",
        ethnicity_labels="none (image-level attributes only)",
        license="Non-commercial research agreement (MMLab, CUHK)",
        license_note="Real celebrity faces; research only, no redistribution; requires signing the agreement.",
        url="https://mmlab.ie.cuhk.edu.hk/projects/CelebA.html",
        citation="Liu et al., Deep Learning Face Attributes in the Wild, ICCV 2015",
        layout="img_align_celeba.zip (flat files) + identity_CelebA.txt mapping file -> needs CSV adapter",
        requires_authorization=False,
        real_faces=True,
        presets={},
        notes="Registered for reference; flat-file layout keyed by identity_CelebA.txt needs a dedicated adapter.",
    ),
    "afad": DatasetSpec(
        key="afad",
        name="AFAD (Asian Face Age Dataset)",
        kind="real",
        role="attribute-slice",
        adapter=None,
        identities="no identity labels (age/gender only)",
        images="160,000+ Asian face images with age (15-40) and gender labels",
        images_per_identity="1",
        ethnicity_labels="all Asian by construction; age/gender labels, no identity grouping",
        license="Research use (see original paper / project page); mirrors exist on community hubs",
        license_note=(
            "Images collected for age estimation; without identity labels it cannot form "
            "genuine/impostor pairs, so it is reference-only for this project."
        ),
        url="https://openaccess.thecvf.com/content_cvpr_2016/html/Niu_Ordinal_Regression_With_CVPR_2016_paper.html",
        citation="Niu et al., Ordinal Regression with Multiple Output CNN for Age Estimation, CVPR 2016 (AFAD)",
        layout="community mirrors (e.g. AFAD tarball.zip) with age/gender labels, no identity folders",
        requires_authorization=False,
        real_faces=True,
        presets={},
        notes="Real Asian images but attribute-level only; not usable for verification pairs.",
    ),
    "att_orl": DatasetSpec(
        key="att_orl",
        name="AT&T / ORL face database (Olivetti faces)",
        kind="real",
        role="real-general-eval",
        adapter="identity_folder",
        identities="40 identities",
        images="400 images (10 per identity), 92x112 grayscale PGM",
        images_per_identity="10",
        ethnicity_labels="none (1992 Cambridge lab cohort, grayscale frontal faces)",
        license="Research use (AT&T Laboratories Cambridge / ORL; mirror repo adds an MIT file, original terms govern)",
        license_note=(
            "Classic small research database; free for research/non-commercial use with citation. "
            "Grayscale 92x112 images are tightly cropped frontal faces with pose/expression/glasses "
            "variation, suitable for a real-face smoke run, not for modern accuracy claims."
        ),
        url="https://www.cl.cam.ac.uk/research/dtg/attarchive/facedatabase.html",
        citation=(
            "Samaria & Harter, Parameterisation of a Stochastic Model for Human Face Identification, "
            "WACV 1994 (AT&T Laboratories Cambridge / ORL database)"
        ),
        layout="<root>/<01..40>/*.pgm (10 images each); our copy is nested under train_faces/train_faces/",
        requires_authorization=False,
        real_faces=True,
        presets={
            "orl-40": {
                "n_known": 28,
                "n_unknown": 12,
                "images_per_identity": 10,
                "calib_ratio": 0.70,
            },
            "orl-mini": {
                "n_known": 16,
                "n_unknown": 8,
                "images_per_identity": 10,
                "calib_ratio": 0.75,
            },
        },
        notes=(
            "Small real human-face dataset already placed under E:/ShiXun/deeplearn/shuju. "
            "Images are pre-cropped and 92x112, so run evaluation with --detector none "
            "(no extra cropping); 40 identities x 10 images give 360 test genuine pairs and "
            "2,800 test impostor pairs under orl-40."
        ),
    ),
    "synthpar_zero": DatasetSpec(
        key="synthpar_zero",
        name="SynthPar-Zero (synthetic faces with demographic parity)",
        kind="synthetic",
        role="attribute-slice",
        adapter=None,
        identities="no identity labels (each sample is an independent generated face)",
        images="80,000 synthetic images, balanced across 4 races x 2 sexes",
        images_per_identity="1",
        ethnicity_labels="image-level: Asian, White, Indian, Black",
        license="MIT (code, dataset and model)",
        license_note=(
            "StyleGAN2 generator conditioned on race/sex and trained with VGGFace2 labels; "
            "useful for image-level score distributions, not for genuine/impostor pairs."
        ),
        url="https://github.com/pravsels/SynthPar-Zero",
        citation="SynthPar-Zero: Synthetic Faces with Demographic Parity (GitHub pravsels/SynthPar-Zero)",
        layout="Hugging Face dataset pravsels/synthpar-zero (sharded zips)",
        requires_authorization=False,
        real_faces=False,
        presets={},
        notes="Registered for reference (image-level demographic slices only; no adapter).",
    ),
    "fairface": DatasetSpec(
        key="fairface",
        name="FairFace",
        kind="real",
        role="attribute-slice",
        adapter=None,
        identities="no identity labels released",
        images="108,501 images",
        images_per_identity="1",
        ethnicity_labels="7 race groups (East Asian, Southeast Asian, Indian, White, Black, Latino, Middle Eastern)",
        license="CC BY 4.0",
        license_note="Image-level attributes only; cannot form genuine/impostor pairs.",
        url="https://github.com/joojs/fairface",
        citation="Karkkainen & Joo, FairFace, WACV 2021",
        layout="fairface-img-*.zip + fairface_label_*.csv",
        requires_authorization=False,
        real_faces=True,
        presets={},
        notes=(
            "Attribute-level demographic benchmark; planned for an image-level score "
            "distribution comparison, not for identity pairs (adapter not implemented)."
        ),
    ),
}


def get_spec(key: str) -> DatasetSpec:
    try:
        return REGISTRY[key]
    except KeyError as exc:
        known = ", ".join(REGISTRY)
        raise KeyError(f"unknown dataset source {key!r}; supported: {known}") from exc


def list_specs() -> list[DatasetSpec]:
    return list(REGISTRY.values())


def normalize_ethnicity(raw: str | None) -> str:
    """Map a race/ethnicity label to one of the project's three slice values."""

    if raw is None:
        return ETHNICITY_UNSPECIFIED
    value = str(raw).strip()
    if not value:
        return ETHNICITY_UNSPECIFIED
    lowered = value.lower().replace("-", " ").replace("_", " ")
    asian = {name.lower().replace("-", " ").replace("_", " ") for name in ASIAN_RACE_NAMES}
    non_asian = {name.lower().replace("-", " ").replace("_", " ") for name in NON_ASIAN_RACE_NAMES}
    if lowered in asian:
        return ETHNICITY_ASIAN
    if lowered in non_asian:
        return ETHNICITY_NON_ASIAN
    return ETHNICITY_UNSPECIFIED

import pytest
from facesynth.dataset.manifest import build_manifest
from facesynth.eval.pairs import pairs_for_split


def _manifest(n_identities=6, images_per_identity=3):
    identities = []
    for identity_index in range(n_identities):
        label = f"id_{identity_index:02d}"
        identities.append(
            {
                "label": label,
                "split": "calib" if identity_index < 4 else "test",
                "images": [
                    {
                        "image_id": f"{label}_{image_index}",
                        "index": image_index,
                        "rel_path": f"{label}/{image_index}.ppm",
                        "sha256": "0" * 64,
                        "width": 24,
                        "height": 24,
                    }
                    for image_index in range(images_per_identity)
                ],
            }
        )
    return build_manifest(
        dataset_id="pairs-test",
        name="pairs fixture",
        preset="fixture",
        seed=1,
        source={"name": "unit-test"},
        selection={},
        identities=identities,
    )


def test_no_sampling_when_cap_is_large():
    manifest = _manifest()
    pairs = pairs_for_split(manifest, "test")
    assert pairs.impostor_sampled is False
    assert pairs.impostor_total == len(pairs.impostor) == 9
    assert len(pairs.genuine) == 6
    capped = pairs_for_split(manifest, "test", max_impostor_pairs=100)
    assert capped == pairs


def test_cap_samples_deterministically_and_keeps_pairs_valid():
    manifest = _manifest()
    full = pairs_for_split(manifest, "test")
    first = pairs_for_split(manifest, "test", max_impostor_pairs=5, seed=11)
    second = pairs_for_split(manifest, "test", max_impostor_pairs=5, seed=11)
    other_seed = pairs_for_split(manifest, "test", max_impostor_pairs=5, seed=12)

    assert first == second
    assert first.impostor_sampled is True
    assert first.impostor_total == 9
    assert len(first.impostor) == 5
    assert len(first.genuine) == len(full.genuine)  # genuine pairs are never capped
    assert len({pair.pair_id for pair in first.impostor}) == 5
    for pair in first.impostor:
        assert pair.same_identity is False
        assert pair.identity_a != pair.identity_b
        assert pair.image_a.startswith(f"{pair.identity_a}_")
        assert pair.image_b.startswith(f"{pair.identity_b}_")
        upper = (
            (pair.image_a, pair.image_b)
            if pair.image_a < pair.image_b
            else (pair.image_b, pair.image_a)
        )
        assert any(
            (full_pair.image_a, full_pair.image_b) == upper
            or (full_pair.image_b, full_pair.image_a) == upper
            for full_pair in full.impostor
        )
    assert [pair.pair_id for pair in first.impostor] != [
        pair.pair_id for pair in other_seed.impostor
    ]


def test_cap_rejects_non_positive_values():
    manifest = _manifest()
    with pytest.raises(ValueError, match="max_impostor_pairs"):
        pairs_for_split(manifest, "test", max_impostor_pairs=0)

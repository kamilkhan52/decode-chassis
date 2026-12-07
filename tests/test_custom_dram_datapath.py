import pytest

from search import device as D
from search import evaluator as E


ENVELOPE = E.envelope()
DEVICE = dict(package="standard", die_capacity_gbit=18, bandwidth_per_die_gbs=120, link_rate_gts=16)
REFERENCE = dict(bank_groups=16, column_bytes=32)


def test_explicit_column_reference_reproduces_legacy_memory():
    legacy = D.validate_device(dict(DEVICE, bit_density_gbit_mm2=0.25), ENVELOPE)
    explicit = D.validate_device(dict(DEVICE, column_organization=REFERENCE), ENVELOPE)
    assert D.validate_device(explicit, ENVELOPE) == explicit
    assert D.memory_entry(explicit, ENVELOPE) == D.memory_entry(legacy, ENVELOPE)


@pytest.mark.parametrize(("org", "ceiling"), [(dict(REFERENCE, bank_groups=24), 192), (dict(REFERENCE, column_bytes=64), 256)])
def test_expansion_charges_density_area_price_and_energy(org, ceiling):
    base = D.validate_device(dict(DEVICE, column_organization=REFERENCE, link_rate_gts=24), ENVELOPE)
    scaled = D.validate_device(dict(DEVICE, column_organization=org, link_rate_gts=24), ENVELOPE)
    x, y = (D.memory_entry(d, ENVELOPE) for d in (base, scaled))
    core = D.column_organization(org, ENVELOPE)
    assert core["column_gbs"] == ceiling
    assert core["core_limit_gbs"] == 150
    assert core["bit_density_gbit_mm2"] == pytest.approx(0.198)
    assert y["dram_die_mm2"]["mid"] - x["dram_die_mm2"]["mid"] == pytest.approx(18 / 0.198 - 18 / 0.25)
    assert y["memory"]["usd_per_gb"]["mid"] > x["memory"]["usd_per_gb"]["mid"]
    assert y["memory"]["io_pj_per_bit"]["high"] - x["memory"]["io_pj_per_bit"]["high"] == pytest.approx(0.60)


@pytest.mark.parametrize(("changes", "error"), [
    (dict(bit_density_gbit_mm2=0.431), "derived from column_organization"),
    (dict(bandwidth_per_die_gbs=121, link_rate_gts=24), "column organization ceiling 120"),
    (dict(bandwidth_per_die_gbs=151, column_organization=dict(REFERENCE, bank_groups=24), link_rate_gts=24),
     "column organization ceiling 150"),
    (dict(bandwidth_per_die_gbs=150, column_organization=dict(REFERENCE, bank_groups=24)), "at most 120 GB/s"),
    (dict(column_organization=dict(REFERENCE, bank_groups=17)), "must use 16 or 24"),
    (dict(column_organization=dict(REFERENCE, density=0.431)), "requires exactly"),
    (dict(column_organization=dict(bank_groups=24, column_bytes=64)), "outside the envelope"),
    (dict(package="advanced", link_rate_gts=None), "column_organization applies"),
])
def test_column_organization_enforces_physical_bounds(changes, error):
    dev = dict(DEVICE, column_organization=REFERENCE)
    dev.update(changes)
    if dev.get("link_rate_gts") is None:
        del dev["link_rate_gts"]
    with pytest.raises(ValueError, match=error):
        D.validate_device(dev, ENVELOPE)

"""Annex C and the basis line show readable titles only (live red-team, 2026-12-07)."""
import pytest

from country_programme_context import ProgrammeRecord, _build_source_links, is_presentable_source_title


@pytest.mark.parametrize("title", ["content", "georgia", "download", "SoRP_ICD_03Mar26_EN_Clean",
                                   "Sri0Lanka000Co0fected0Areas0Project",
                                   "cameroon country partnership framework for the period fy25 29"])
def test_unreadable_titles_rejected(title):
    assert not is_presentable_source_title(title)


@pytest.mark.parametrize("title", ["Nigeria - Country Partnership Framework for the Period FY21-FY25",
                                   "World Bank Engagement in Situations of Conflict",
                                   "CAR ICR Final Emergency Food Crisis Response Project Sept 30 2016"])
def test_real_titles_kept(title):
    assert is_presentable_source_title(title)


def test_web_strategy_entries_must_name_a_strategy():
    fields = ProgrammeRecord.__dataclass_fields__
    def rec(title, url):
        base = {name: "" for name in fields}
        base.update(kind="cpf_summary", title=title, url=url, is_peer=False)
        return ProgrammeRecord(**{k: v for k, v in base.items() if k in fields})
    links = _build_source_links([
        rec("World Bank Group Confirms Support to Syria's Recovery", "https://a.example/1"),
        rec("Final CPF", "https://a.example/2"),
        rec("Nigeria Country Partnership Framework (CPF)", "https://a.example/3"),
    ])
    assert [item["title"] for item in links] == ["Nigeria Country Partnership Framework (CPF)"]

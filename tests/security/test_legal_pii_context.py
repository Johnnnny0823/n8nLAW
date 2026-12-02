"""Normal legal terms must survive PII redaction without permitting synthetic names."""
import pytest
from gateway.security import redact

@pytest.mark.parametrize('text',[
    '高利貸，是否涉及刑責？',
    '許可證：行政機關可以撤銷嗎？',
    '林木、土地的所有權爭議',
    '姓名、名稱與匿名資料有何差別？',
    '許可證、許可處分與信賴保護。',
])
def test_legal_terms_are_not_personal_names(text):
    assert redact(text)==(text,{})

@pytest.mark.parametrize('name',['陳測試','林範例','張三','王小明'])
def test_synthetic_names_remain_masked(name):
    text='合成資料：'+name+'；請分析法律問題。'
    masked,counts=redact(text)
    assert name not in masked and counts.get('NAME')==1

@pytest.mark.parametrize('name',['林木','許可證'])
def test_explicit_name_label_has_priority_over_domain_term(name):
    masked,counts=redact('姓名：'+name+'；以上為合成資料。')
    assert name not in masked and counts.get('NAME')==1

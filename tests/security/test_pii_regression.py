import pytest
from gateway.security import redact

@pytest.mark.parametrize('value,label',[
    ('陳測試','NAME'),('123456789012','ACCOUNT'),('測試市測試路100號','ADDRESS'),
    ('test@example. invalid','EMAIL'),('test @ example .\ninvalid','EMAIL'),
    ('ｔｅｓｔ＠ｅｘａｍｐｌｅ．ｉｎｖａｌｉｄ','EMAIL'),('te\u200bst@example.invalid','EMAIL'),
    ('tеst@example.invalid','EMAIL'),('Ａ１２３４５６７８９','ID'),('A 1 2 3 4 5 6 7 8 9','ID'),
    ('Al23456789','ID'),('0912–345–678','PHONE'),('+886 912 345 678','PHONE'),('09\n12 345 678','PHONE'),
    ('林範例','NAME'),('臺北市大安區合成路42號','ADDRESS'),('0987.654.321','PHONE')])
def test_observed_and_new_pii_variants(value,label):
    suffix=' 民法第１８４條：①侵權責任，金額100000元。'
    masked,counts=redact(value+suffix)
    assert value not in masked
    assert counts[label]>=1
    assert suffix in masked

def test_mixed_sensitive_fields_and_no_legal_overredaction():
    value='姓名：林範例；A123456789；test@example. invalid；0912–345–678'
    masked,counts=redact(value)
    assert all(s not in masked for s in ['林範例','A123456789','test@example','0912'])
    assert set(counts)>={'NAME','ID','EMAIL','PHONE'}
    legal='陳述、許可、林地、金錢；民法第184條、民事訴訟法第277條。'
    assert redact(legal)==(legal,{})

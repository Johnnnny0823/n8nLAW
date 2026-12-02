"""Synthetic unit fixtures for strict per-article review; live official acceptance is separate."""
from copy import deepcopy
import pytest
from gateway.article_review import parse_article_review
from gateway.security import digest

LAW='勞動基準法'
URL='https://law.moj.gov.tw/LawClass/LawAll.aspx?pcode=N0030001'
TEXT='合成測試條文：勞工工作時間應依規定處理。'
HISTORY='中華民國一百零四年六月三日修正公布第 4、30、79、86 條條文；並自一百零五年一月一日施行'
HTML='<a id="hlLawName">勞動基準法</a><tr id="trLNNDate"><td>合成版本</td></tr><div class="law-reg"><div class="row"><div class="col-no">第30條</div><div class="col-data"><div class="law-article">'+TEXT+'</div></div></div></div>'

def review():
    return {'schemaVersion':1,'lawName':LAW,'version':'合成版本','articles':[{
        'articleNumber':'30','contentHash':digest(TEXT),'effectiveDate':'2016-01-01',
        'effectiveDateText':'一百零五年一月一日','commencementStatement':HISTORY}]}

def test_review_selects_exact_official_text_and_explicit_commencement():
    rows=parse_article_review(HTML,LAW,URL,HISTORY,review())
    assert len(rows)==1
    assert rows[0]['text']==TEXT and rows[0]['effectiveDate']=='2016-01-01'
    assert rows[0]['temporalReview']['sourceUrl'].endswith('LawHistory.aspx?pcode=N0030001')

@pytest.mark.parametrize('mode',['changed_text','changed_version','unknown_article','missing_statement','wrong_date','unrelated_article','future_date','wrong_source','duplicate'])
def test_review_refuses_unsubstantiated_or_changed_data(mode):
    data=review();html=HTML;history=HISTORY;url=URL
    if mode=='changed_text':html=html.replace(TEXT,'被修改的合成條文')
    if mode=='changed_version':data['version']='其他版本'
    if mode=='unknown_article':data['articles'][0]['articleNumber']='999'
    if mode=='missing_statement':history='找不到施行說明'
    if mode=='wrong_date':data['articles'][0]['effectiveDate']='2015-06-03'
    if mode=='unrelated_article':data['articles'][0]['commencementStatement']=HISTORY.replace('4、30、79、86','4、31、79、86');history=data['articles'][0]['commencementStatement']
    if mode=='future_date':
        data['articles'][0].update({'effectiveDate':'2999-01-01','effectiveDateText':'一千零八十八年一月一日','commencementStatement':HISTORY.replace('一百零五年一月一日','一千零八十八年一月一日')});history=data['articles'][0]['commencementStatement']
    if mode=='wrong_source':url='https://example.invalid/LawAll.aspx?pcode=N0030001'
    if mode=='duplicate':data['articles'].append(deepcopy(data['articles'][0]))
    with pytest.raises(ValueError):parse_article_review(html,LAW,url,history,data)

def test_pending_selected_article_is_rejected():
    html=HTML+'<table><tr><th>生效狀態</th><td>本法規部分尚未生效。第30條。</td></tr></table>'
    with pytest.raises(ValueError):parse_article_review(html,LAW,URL,HISTORY,review())

def test_old_commencement_cannot_be_attached_to_current_text():
    later='中華民國一百零七年一月三十一日修正公布第30條條文；自一百零七年三月一日施行'
    with pytest.raises(ValueError,match='superseded'):
        parse_article_review(HTML,LAW,URL,later+'\n'+HISTORY,review())

def test_conditional_commencement_requires_separate_review():
    data=review();data['articles'][0]['commencementStatement']=HISTORY+'；但第30條施行日期另定'
    with pytest.raises(ValueError,match='ambiguous'):
        parse_article_review(HTML,LAW,URL,data['articles'][0]['commencementStatement'],data)

@pytest.mark.asyncio
async def test_full_law_mode_still_requires_six_laws(env):
    import httpx
    from gateway.update import Updater
    _,_,store=env
    async with httpx.AsyncClient() as client:
        updater=Updater(client,'http://qdrant','http://ollama','synthetic',store)
        with pytest.raises(ValueError,match='incomplete_law_coverage'):
            await updater.build(parse_article_review(HTML,LAW,URL,HISTORY,review()))

@pytest.mark.asyncio
async def test_reviewed_mode_requires_commencement_proof(env,article):
    import httpx
    from gateway.update import Updater
    _,_,store=env
    async with httpx.AsyncClient() as client:
        updater=Updater(client,'http://qdrant','http://ollama','synthetic',store)
        with pytest.raises(ValueError,match='unsubstantiated_article_review'):
            await updater.build_reviewed_articles([article])

@pytest.mark.asyncio
async def test_reviewed_mode_preserves_existing_collection_shrink_guard(env):
    import httpx
    from tests.integration.test_rag_update import FakeUpdater
    _,_,store=env
    async with httpx.AsyncClient() as client:
        updater=FakeUpdater(client,store)
        with pytest.raises(ValueError,match='unexpected_dataset_shrinkage'):
            await updater.build_reviewed_articles(parse_article_review(HTML,LAW,URL,HISTORY,review()))

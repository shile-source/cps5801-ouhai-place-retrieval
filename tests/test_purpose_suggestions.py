from src.evaluation.purpose_suggestions import propose


def record(category,**values):
    return dict(name='合成测试地点',category=category,description='',**values)


def test_wrong_primary_type_wins_over_missing_optional_details():
    assert propose('优先挑选座位充足的书屋，希望藏书丰富',record('公园'))['grade']==0
    assert propose('希望有商业街，优先选择可以玩桌游的地方',record('城市书房'))['grade']==0
    value=propose('希望有绿植园林，优先选择可以野餐的地方',record('公园'))
    assert value['grade']==1 and not value['current_facilities_verified']


def test_activity_affordances_do_not_require_literal_date_tags():
    value=propose('我想去一个适合恋爱约会的地方',record('运动场',source_tags={'sport':'basketball'}))
    assert value['grade']==1 and value['reasoning_kind']=='explicit_commonsense_inference'
    assert propose('我想去一个适合恋爱约会的地方',record('城市书房'))['grade']==1
    assert propose('我想去一个适合散步、吹吹风的地方',record('公园'))['grade']==2


def test_partial_match_preserves_specific_unknowns_and_no_count_threshold():
    value=propose('优先挑选座位充足的书屋，希望藏书丰富',record('图书馆'))
    assert value['grade']==1 and '旧数值阈值' in value['basis']
    assert propose('希望有运动场，优先选择篮球场',record('运动场',source_tags={'sport':'skateboard'}))['grade']==1
    assert propose('希望有运动场，优先选择篮球场',record('运动场',source_tags={'sport':'basketball'}))['grade']==2
    assert propose('希望有餐饮店铺，优先选择可以吃甜品的地方',record('城市书房'))['grade']==0
    # A park's existence alone still does not establish an explicit playground.
    assert propose('希望有儿童游乐设施',record('公园'))['grade'] is None

"""One-time original-MySQL route walkthrough before taking the frozen snapshot."""
import base64
import io
import json
from pathlib import Path
import re
import sys

from migration_common import (ROOT, TABLES, checksum, columns, config, quote, source_connect,
    source_query, source_snapshot, timestamp, write_json)


def run(cfg):
    sys.path.insert(0, str(ROOT))
    from sqlalchemy.engine import URL
    from app import create_app, db
    from app.models import Goods, OrderInfo
    credentials = json.loads((ROOT / '.private/app.local.json').read_text())
    source_options = cfg['source'].copy()
    source_options.update(user=credentials['user'], password=credentials['password'])
    source_options['username'] = source_options.pop('user')
    url = URL.create('mysql+pymysql', **source_options, query={'charset':'utf8mb4'})
    app = create_app({'SQLALCHEMY_DATABASE_URI':url})
    output = ROOT / 'evidence/migration/source'
    if (output / 'walkthrough.json').exists():
        raise RuntimeError('Walkthrough already recorded; refusing to create duplicate demonstration records.')
    output.mkdir(parents=True, exist_ok=True)
    steps = []
    def token(client, path):
        html = client.get(path).get_data(as_text=True)
        match = re.search(r'name="csrf_token"[^>]*value="([^"]+)"',html)
        if not match:
            match = re.search(r'<meta name="csrf-token" content="([^"]+)"',html)
        if not match:
            raise RuntimeError('CSRF token not found: ' + path)
        return match[1]
    def post(client, path, data, page='/auth/login', expect=302):
        data['csrf_token'] = token(client,page)
        response = client.post(path,data=data)
        assert response.status_code == expect, (path,response.status_code,response.get_data(as_text=True)[:200])
        steps.append({'route':path,'http_status':response.status_code,'redirect':response.headers.get('Location')})
        return response
    def login(client,user):
        post(client,'/auth/login',{'username':user,'password':'123456'})
        with client.session_transaction() as session:
            assert session.get('username') == user
    seller,buyer,admin = app.test_client(),app.test_client(),app.test_client()
    login(seller,'zhangsan')
    with app.app_context():
        existing = Goods.query.filter_by(title='组长迁移验证教材 演示数据').first()
        gid = existing.goods_id if existing else None
    # Valid one-pixel PNG, deliberately labeled as demonstration product material.
    png = base64.b64decode('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+j3ioAAAAASUVORK5CYII=')
    if gid is None:
        post(seller,'/publish', {'title':'组长迁移验证教材 演示数据','category_id':'1',
        'description':"中文，逗号与换行\n原价为 NULL，保留单引号 ' 与金额精度。",'price':'18.80',
            'region':'北区','condition_level':'used','images':(io.BytesIO(png),'migration-demo.png')}, page='/publish')
    with app.app_context():
        goods = Goods.query.filter_by(title='组长迁移验证教材 演示数据').one()
        gid = goods.goods_id
    login(buyer,'lisi')
    with app.app_context():
        existing_order = OrderInfo.query.filter_by(goods_id=gid).first()
        oid = existing_order.order_id if existing_order else None
    if oid is None:
        post(buyer,'/favorite/add',{'goods_id':str(gid)})
        post(buyer,'/order/create',{'goods_id':str(gid),'remark':'迁移前通过原系统完成的演示交易'})
        with app.app_context():
            oid = OrderInfo.query.filter_by(goods_id=gid).one().order_id
        post(seller,f'/order/{oid}/confirm',{})
        post(buyer,f'/order/{oid}/complete',{})
        post(buyer,'/review/create',{'order_id':str(oid),'rating':'5','content':"组长基线演示：中文，换行\n与单引号 ' 均保留。"},page=f'/review/create?order_id={oid}')
    with app.app_context():
        order = OrderInfo.query.get(oid)
        assert order.status == 'completed' and order.review is not None
        steps.append({'check':'persisted completed trade and review','goods_id':gid,'order_id':oid,'passed':True})
    login(admin,'admin')
    post(admin,'/admin/goods/6/off_shelf',{})
    for name,client,path in [('home',seller,'/'),('completed-order',buyer,f'/order/{oid}'),('favorites',buyer,'/favorite/my'),('admin-logs',admin,'/admin/logs')]:
        response = client.get(path)
        assert response.status_code == 200
        (output / (name+'.html')).write_text(response.get_data(as_text=True),encoding='utf-8')
    write_json(output / 'walkthrough.json',{'captured_at':timestamp(),'type':'Original Flask route walkthrough with CSRF enabled; not browser UI regression',
        'status':'PASSED','demonstration_goods_id':gid,'demonstration_order_id':oid,'steps':steps})
    source = source_connect(cfg)
    try:
        source_snapshot(source)
        baseline = {'captured_at':timestamp(),'source_version':source_query(source,'SELECT VERSION()')[0][0],
            'session_settings':source_query(source,'SELECT @@session.time_zone,@@global.time_zone,@@sql_mode'), 'tables':[]}
        for table,(pk,_) in TABLES.items():
            rows = source_query(source,'SELECT '+','.join(quote(c,True) for c in columns(table)) + f' FROM {quote(table,True)} ORDER BY {quote(pk,True)}')
            baseline['tables'].append({'table':table,'rows':len(rows),'min_id':min((r[0] for r in rows),default=None),
                'max_id':max((r[0] for r in rows),default=None),'sha256':checksum(rows)})
        write_json(output / 'baseline.json',baseline)
    finally:
        source.rollback()
        source.close()
    print('Original application walkthrough passed; source baseline captured. Stop all source writers now.')


if __name__ == '__main__':
    run(config())

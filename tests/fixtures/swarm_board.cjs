const assert = require('node:assert/strict');
const vm = require('node:vm');
const pluginResponse = require(process.argv[2]);

const swarmUrl = 'plugin://swarm--swarm_board-42000';
const htmlType = 'text/html; charset=utf-8';
const scriptType = 'application/javascript; charset=utf-8';
const csp = "frame-src 'none'; child-src 'none'";
const html = `<html lang="en"><meta http-equiv="Content-Security-Policy" content="${csp}">
  <title>Swarm</title><section data-testid="swarm-board">
    <button data-tab="feed" data-testid="swarm-tab-feed">Board<span></span></button>
    <input placeholder="Search" aria-label="Search posts">
  </section></html>`;

function respond(response, path = '/') {
    return pluginResponse(response, null, new URL(swarmUrl + path));
}

async function run() {
    const localized = await respond(new Response(html, { headers: {
        'content-type': htmlType,
        'content-length': String(Buffer.byteLength(html)),
        'content-security-policy': csp,
        'etag': '"official"',
        'cache-control': 'private, max-age=60',
    } }), '/?conversationId=example');
    assert.equal(localized.headers.get('content-type'), htmlType);
    assert.equal(localized.headers.get('content-security-policy'), csp);
    assert.equal(localized.headers.get('cache-control'), 'private, max-age=60');
    assert.equal(localized.headers.get('etag'), null);
    assert.equal(localized.headers.get('content-length'), null);
    const doc = await localized.text();
    assert.match(doc, /<html lang="zh-CN">/);
    assert.ok(doc.includes(`content="${csp}"`));
    assert.match(doc, /<title>蜂群<\/title>/);
    assert.match(doc, /data-tab="feed" data-testid="swarm-tab-feed">看板<span>/);
    assert.match(doc, /placeholder="搜索" aria-label="搜索消息"/);

    const app = `/* Native Swarm Board frontend. */
      ({ title: s.title || 'Untitled swarm',
         live: stale ? 'Reconnecting' : 'Live',
         toggle: open ? 'Show less' : 'Show more',
         message: s.message, path: s.path });`;
    const appResponse = await respond(new Response(app, { headers: { 'content-type': scriptType } }), '/app.js');
    const model = { title: 'Untitled swarm', message: 'Show more', path: 'Live' };
    const state = { s: model, stale: true, open: false };
    const render = new vm.Script(await appResponse.text());
    const data = render.runInNewContext(state);
    assert.deepEqual({ ...data }, { ...model, live: '正在重新连接', toggle: '展开' });
    const withoutTitle = render.runInNewContext({ ...state, s: { ...model, title: '' } });
    assert.equal(withoutTitle.title, '未命名蜂群');

    const hive = `const COPY_UI = { team:'The team', running:'Running' };
      const ui = (k) => narrator[k] || COPY_UI[k];
      ({ team: ui('team'), running: ui('running') });`;
    const hiveResponse = await respond(new Response(hive, { headers: { 'content-type': scriptType } }), '/hive.js');
    const hiveRender = new vm.Script(await hiveResponse.text());
    const hiveData = hiveRender.runInNewContext({ narrator: { running: 'Running' } });
    assert.deepEqual({ ...hiveData }, { team: '团队', running: 'Running' });

    for (const url of [
        swarmUrl + '/api/swarm',
        swarmUrl + '/api/swarm/raw',
        swarmUrl + '/narrator_bootstrap.js',
        'plugin://other--swarm_board-42000/',
        'plugin://swarm--swarm_board-42000.example/',
        'https://swarm--swarm_board-42000/',
    ]) {
        const response = new Response(html, { headers: { 'content-type': htmlType } });
        assert.equal(pluginResponse(response, null, new URL(url)), response);
        assert.equal(response.bodyUsed, false);
    }

    const api = JSON.stringify({ title: 'Swarm', message: 'Show more' });
    const responses = [
        [api, { 'content-type': 'application/json' }, 200],
        [html, { 'content-type': htmlType, 'content-encoding': 'gzip' }, 200],
        [html, { 'content-type': htmlType, 'content-range': 'bytes 0-5/6' }, 200],
        [html, { 'content-type': htmlType, 'content-length': '524289' }, 200],
        [html, { 'content-type': htmlType }, 404],
        [null, { location: swarmUrl }, 302],
        [null, { 'content-type': htmlType }, 304],
        [null, { 'content-type': htmlType }, 200],
    ];
    for (const [body, headers, status] of responses) {
        const response = new Response(body, { status, headers });
        assert.equal(respond(response), response);
        assert.equal(await response.text(), body ?? '');
    }
    for (const unchanged of ['<title>Swarm</title>', html + ' '.repeat(512 * 1024)]) {
        const response = new Response(unchanged, { headers: { 'content-type': htmlType } });
        assert.equal(await respond(response), response);
        assert.equal(await response.text(), unchanged);
    }
    const invalid = new Response(new Uint8Array([0xff]), { headers: { 'content-type': htmlType } });
    assert.equal(await respond(invalid), invalid);
    assert.deepEqual(new Uint8Array(await invalid.arrayBuffer()), new Uint8Array([0xff]));
}

run().catch((error) => {
    console.error(error);
    process.exitCode = 1;
});

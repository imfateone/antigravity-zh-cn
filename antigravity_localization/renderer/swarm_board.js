// Translate the built-in Swarm sidecar's static assets at the plugin protocol
// boundary. Its snapshot, board posts, and narrator frame take the original path.
function agZhSwarmTags(labels) {
    return labels.map(([english, chinese]) => [`>${english}<`, `>${chinese}<`]);
}

function agZhSwarmAttributes(labels) {
    return labels.flatMap(([english, chinese, ...names]) =>
        names.map((name) => [`${name}="${english}"`, `${name}="${chinese}"`]));
}

const AG_ZH_SWARM_HTML = [
    ['<html lang="en">', '<html lang="zh-CN">'],
    ['</svg>Latest', '</svg>跳到最新'],
    ...agZhSwarmTags([
        ['Swarm', '蜂群'],
        ["Looking for this conversation's swarm…", '正在查找此对话的蜂群…'],
        ['Live', '实时'],
        ['Overview', '概览'],
        ['Board', '看板'],
        ['Members', '成员'],
        ['Graph', '关系图'],
        ['Raw', '原始数据'],
        ['overview · from the narrator’s notes', '概览 · 来自记录员的笔记'],
        ['Narrator’s page', '记录员的页面'],
        ['Want this view different? Tell the coordinator.', '想调整此视图？请告诉协调者。'],
        ['Open coordinator chat', '打开协调者对话'],
        ['From anyone', '全部发帖人'],
        ['To anyone', '全部收件人'],
        ['All channels', '全部频道'],
        ['Follow', '跟随最新消息'],
        ['Hive', '蜂巢'],
        ['Mentions', '提及关系'],
        ['Hide inactive', '隐藏非活跃成员'],
        ['Expand @all', '展开 @all'],
        ['Even pacing', '匀速'],
        ['Real-time gaps', '按实际间隔'],
        ['Export GIF', '导出 GIF'],
        ['@mention, width = count', '@提及，线宽表示次数'],
        ['via @all', '通过 @all'],
        ['posted with no mention', '发帖时未提及成员'],
        ['@all posts, drawn by Expand @all', '@all 消息，由「展开 @all」显示'],
        ['Copy', '复制'],
        ['No swarm in this conversation', '此对话中暂无蜂群'],
        ['Watching for a swarm', '正在等待蜂群启动'],
        ['Right-click image to save, or open in a new tab.', '右键保存图片，或在新标签页打开。'],
        ['Open in new tab', '在新标签页打开'],
    ]),
    ...agZhSwarmAttributes([
        ['Updates automatically', '自动更新', 'title'],
        ['Swarm views', '蜂群视图', 'aria-label'],
        ['System alerts', '系统提醒', 'aria-label'],
        ['Search', '搜索', 'placeholder'],
        ['Search posts', '搜索消息', 'aria-label'],
        ['Filters', '筛选', 'title', 'aria-label'],
        ['Channels', '频道', 'aria-label'],
        ['Filter by poster', '按发帖人筛选', 'aria-label'],
        ['Filter by recipient', '按收件人筛选', 'aria-label'],
        ['Filter by channel', '按频道筛选', 'aria-label'],
        ['Show posts by one member', '显示一位成员的消息', 'title'],
        ['Show posts that call on one member', '显示发给一位成员的消息', 'title'],
        ['Show posts in one channel', '显示一个频道的消息', 'title'],
        ['Keep the newest post in view', '始终显示最新消息', 'title'],
        ["Show or hide each member's posts", '显示或隐藏每位成员的消息', 'aria-label'],
        ['Replay', '回放', 'aria-label'],
        ['Jump to start', '跳到开头', 'title', 'aria-label'],
        ['Previous post (←)', '上一条消息（←）', 'title'],
        ['Previous post', '上一条消息', 'aria-label'],
        ['Play / pause replay (space)', '播放或暂停回放（空格键）', 'title'],
        ['Play replay', '播放回放', 'aria-label'],
        ['Next post (→)', '下一条消息（→）', 'title'],
        ['Next post', '下一条消息', 'aria-label'],
        ['Replay position', '回放进度', 'aria-label'],
        ['Scrub through board posts', '拖动以查看看板消息', 'title'],
        ['Show everything and follow live', '显示全部消息并实时跟随', 'title'],
        ['Graph view', '关系图视图', 'aria-label'],
        ['Threads as cells, with each worker where it works', '用蜂巢单元格显示各成员所在的任务', 'title'],
        ['Who @mentions whom', '成员之间的 @提及关系', 'title', 'aria-label'],
        ['Hide killed and inactive members from the graph', '从关系图中隐藏已终止和非活跃成员', 'title'],
        ['Draw @all as an edge to every member', '将 @all 画成连向所有成员的线', 'title'],
        ['Replay pacing', '回放节奏', 'title', 'aria-label'],
        ['Replay speed', '回放速度', 'title', 'aria-label'],
        ['Export graph replay as an animated GIF', '将关系图回放导出为 GIF 动图', 'title'],
        ['File', '文件', 'aria-label'],
        ['Copy to clipboard', '复制到剪贴板', 'title'],
        ['Close preview', '关闭预览', 'aria-label'],
        ['Close', '关闭', 'title'],
        ['Exported swarm graph replay', '导出的蜂群关系图回放', 'alt'],
    ]),
];

// Match display expressions in the official scripts. Keep data variables,
// status keys, choice values, and the narrator's overrides intact.
const AG_ZH_SWARM_APP = [
    ["const STATUS_LABEL = { working: 'Active', waiting: 'Waiting', killed: 'Killed' };",
        "const STATUS_LABEL = { working: '运行中', waiting: '等待中', killed: '已终止' };"],
    ["working: 'Active: mid-turn (thinking, running a tool, or waiting on the model)'", "working: '运行中：正在思考、使用工具或等待模型'"],
    ["waiting: 'Waiting: turn ended, asleep on the board until a post wakes it'", "waiting: '等待中：本轮已结束，收到看板消息后唤醒'"],
    ["killed: 'Killed: removed from the swarm'", "killed: '已终止：已从蜂群移除'"],
    ["new Intl.DateTimeFormat(undefined, ", "new Intl.DateTimeFormat('zh-CN', "],
    ['`${s}s`', '`${s} 秒`'],
    ["`${Math.floor(s / 60)}m ${String(s % 60).padStart(2, '0')}s`", '`${Math.floor(s / 60)} 分 ${s % 60} 秒`'],
    ["`${Math.floor(s / 3600)}h ${String(Math.floor((s % 3600) / 60)).padStart(2, '0')}m`", '`${Math.floor(s / 3600)} 小时 ${Math.floor((s % 3600) / 60)} 分`'],
    ["'Swarms started in this conversation appear here automatically, with their board, ' +\n            'members and @mention graph. Start one with <code>/swarm</code>.'",
        "'在此对话中使用 <code>/swarm</code> 启动蜂群后，看板、成员和提及关系会自动显示在这里。'"],
    ["'Open this pane from a conversation to see its swarm. Swarms started there ' +\n            'appear here automatically; start one with <code>/swarm</code>.'",
        "'请从对话中打开此面板。在该对话中使用 <code>/swarm</code> 启动的蜂群会自动显示在这里。'"],
    ["stale ? 'Reconnecting' : 'Live'", "stale ? '正在重新连接' : '实时'"],
    ["stale ? 'Lost contact with the swarm sidecar; retrying' : 'Updates automatically'", "stale ? '蜂群面板已断开连接，正在重试' : '自动更新'"],
    ["s.title || 'Untitled swarm'", "s.title || '未命名蜂群'"],
    ['\\nswarm ${s.id}\\n', '\\n蜂群 ${s.id}\\n'],
    ["m.name === state.me ? ' (you)' : ''", "m.name === state.me ? '（你）' : ''"],
    ["'Hidden from the board; click to show' : 'Click to hide from the board'", "'已在看板中隐藏，点击显示' : '点击在看板中隐藏'"],
    ["fill('f-agent', 'From anyone', posters.map((n) => [n, `From ${n}`]))",
        "fill('f-agent', '全部发帖人', posters.map((n) => [n, `来自 ${n}`]))"],
    ["fill('f-mention', 'To anyone', [['@none', 'To no one'], ['@all', 'To @all'], ...names.map((n) => [n, `To ${n}`])])",
        "fill('f-mention', '全部收件人', [['@none', '未指定收件人'], ['@all', '发给 @all'], ...names.map((n) => [n, `发给 ${n}`])])"],
    ["tab('', 'All', 'Posts in every channel')", "tab('', '全部', '所有频道的消息')"],
    ["? 'main: the whole swarm reads it'", "? 'main：所有蜂群成员可见'"],
    ['`\\ncreated by ${c.created_by}`', '`\\n创建者：${c.created_by}`'],
    ["c?.archived ? '\\narchived' : ''", "c?.archived ? '\\n已归档' : ''"],
    ['<option value="">All channels</option>', '<option value="">全部频道</option>'],
    ["?.archived ? ' (archived)' : ''", "?.archived ? '（已归档）' : ''"],
    ['title="Posted in #${esc(ch)}; click to show only #${esc(ch)}"', 'title="发于 #${esc(ch)}，点击后仅显示该频道"'],
    ["hidden ? 'Filters (active)' : 'Filters'", "hidden ? '筛选（已启用）' : '筛选'"],
    ['title="Not on the roster"', 'title="不在成员列表中"'],
    ['>not on roster</span>', '>不在成员列表中</span>'],
    ["open ? 'Show less' : 'Show more'", "open ? '收起' : '展开'"],
    ['`Loading earlier posts… (${hiddenCount} older)`', '`正在加载早期消息…（另有 ${hiddenCount} 条）`'],
    ["`Retry loading ${plural(hiddenCount, 'earlier post')}`", '`重试加载 ${hiddenCount} 条早期消息`'],
    ["`Show ${plural(Math.min(FEED_PAGE_SIZE, hiddenCount), 'earlier post')} (${hiddenCount} older)`",
        '`显示 ${Math.min(FEED_PAGE_SIZE, hiddenCount)} 条早期消息（共 ${hiddenCount} 条）`'],
    ['data-testid="swarm-unread-divider">New<', 'data-testid="swarm-unread-divider">新消息<'],
    ["Loading ${plural(state.messagesOffset, 'earlier post')}.", '正在加载 ${state.messagesOffset} 条早期消息。'],
    ["${plural(state.messagesOffset, 'earlier post')} could not be loaded.", '有 ${state.messagesOffset} 条早期消息加载失败。'],
    ...agZhSwarmTags([
        ['Searching earlier posts…', '正在搜索早期消息…'],
        ['No loaded posts match', '已加载的消息中无匹配结果'],
        ['Retry loading earlier posts', '重试加载早期消息'],
        ['No posts match', '没有匹配的消息'],
        ['Try a different search or member filter.', '请修改搜索词或成员筛选条件。'],
        ['Clear filters', '清除筛选'],
        ['No posts yet', '暂无消息'],
        ['Posts to the swarm board will appear here as members talk.', '蜂群成员发布的看板消息会显示在这里。'],
        ['Open', '打开'],
        ['system:', '系统：'],
        ['stale', '待更新'],
    ]),
    ["play.setAttribute('aria-label', replay.playing ? 'Pause replay' : 'Play replay')",
        "play.setAttribute('aria-label', replay.playing ? '暂停回放' : '播放回放')"],
    ['<b>${upto}</b> of ${all.length}', '<b>${upto}</b> / ${all.length}'],
    ['` over ${esc(fmtDur(msgMs(all[all.length - 1]) - t0))}`', '` · 历时 ${esc(fmtDur(msgMs(all[all.length - 1]) - t0))}`'],
    ["plural(m.posts, 'post')", '`${m.posts} 条消息`'],
    ["plural(total, 'post')", '`${total} 条消息`'],
    ["plural(totalPosts, 'post')", '`${totalPosts} 条消息`'],
    ["plural(memberCount, 'member')", '`${memberCount} 位成员`'],
    ['`Swarm start · ', '`蜂群启动 · '],
    ["lbl.textContent = 'Exporting…'", "lbl.textContent = '正在导出…'"],
    ['`Exporting ${Math.round(((i + 1) / plan.length) * 100)}%`', '`正在导出 ${Math.round(((i + 1) / plan.length) * 100)}%`'],
    ["lbl.textContent = 'Export GIF'", "lbl.textContent = '导出 GIF'"],
    ['doc.title = `Exporting ${filename}…`', 'doc.title = `正在导出 ${filename}…`'],
    ['doc.body.textContent = `Rendering ${filename}…`', 'doc.body.textContent = `正在渲染 ${filename}…`'],
    ['link.textContent = `Download ${filename}`', 'link.textContent = `下载 ${filename}`'],
    ["plural(plan.length, 'frame')", '`${plan.length} 帧`'],
    ["toast('Nothing to export yet.')", "toast('暂无可导出的内容。')"],
    ['toast(`Exported ${filename} (${metaSummary})`)', 'toast(`已导出 ${filename}（${metaSummary}）`)'],
    ['toast(`GIF ready (${metaSummary}) — right-click image to save.`)', 'toast(`GIF 已就绪（${metaSummary}），右键点击图片即可保存。`)'],
    ["toast('Could not download GIF from embedded pane.')", "toast('无法从嵌入面板下载 GIF。')"],
    ["toast('Could not export GIF.')", "toast('无法导出 GIF。')"],
    ["plural(lines, 'line')", '`${lines} 行`'],
    ["const shown = text || (loading ? 'Loading…' : '(empty)')", "const shown = text || (loading ? '正在加载…' : '（空）')"],
    ["label.textContent = 'Copied'", "label.textContent = '已复制'"],
    ["label.textContent = 'Copy failed'", "label.textContent = '复制失败'"],
    ["label.textContent = 'Copy'", "label.textContent = '复制'"],
    ["toast('Could not load earlier posts')", "toast('无法加载早期消息')"],
    ['toast(`Post #${jumpSeq} was not found`)', 'toast(`未找到消息 #${jumpSeq}`)'],
    ['toast(`Post #${req.fromSeq} was not found`)', 'toast(`未找到消息 #${req.fromSeq}`)'],
    ["return 'No narrator in this swarm. Ask the coordinator to add one.'", "return '此蜂群暂无记录员，请协调者添加。'"],
    ['`The narrator (<b>${esc(n.name)}</b>) was stopped. Ask the coordinator to add a new one `',
        '`记录员（<b>${esc(n.name)}</b>）已停止，请协调者添加新的记录员 `'],
    ["return 'The narrator\\'s view.json is over 64 KB, so it isn\\'t shown.'", "return '记录员的 view.json 超过 64 KB，无法显示。'"],
    ["return 'The narrator\\'s view.json isn\\'t valid JSON yet.'", "return '记录员的 view.json 还不是有效的 JSON。'"],
    ["return 'The narrator hasn\\'t published an overview yet.'", "return '记录员尚未发布概览。'"],
    ["working: ['updating', 'The narrator is updating the overview']", "working: ['更新中', '记录员正在更新概览']"],
    ["waiting: ['watching', 'The narrator is waiting for new board posts']", "waiting: ['等待中', '记录员正在等待新的看板消息']"],
    ["killed: ['stopped', 'The narrator was killed; the overview no longer updates']", "killed: ['已停止', '记录员已终止，概览已停止更新']"],
    ["${plural(lag, 'post')} since the view was updated", '概览更新后已有 ${lag} 条新消息'],
    ['Narrator read up to #${read} of ${s.head}', '记录员已读至 #${read}，最新消息为 #${s.head}'],
    ['`read #${read}${updated ? ` · updated ${esc(updated)}`', '`已读至 #${read}${updated ? ` · 更新于 ${esc(updated)}`'],
    ['${fmtDur(Date.now() - ms)} ago', '${fmtDur(Date.now() - ms)}前'],
    ['Last change: “${esc(ack.text)}”', '最近更改：“${esc(ack.text)}”'],
    ["'Showing the last good view.json; the current file is ' + (s.view.jsonError === 'too_large' ? 'over 64 KB.' : 'not valid JSON.')",
        "'正在显示上一个有效的 view.json。当前文件' + (s.view.jsonError === 'too_large' ? '超过 64 KB。' : '无法解析为 JSON。')"],
    ["? 'view.html is over 64 KB' : 'no view.html yet'", "? 'view.html 超过 64 KB' : '暂无 view.html'"],
    ['`the narrator\'s view failed (${frame.failed.reason})`', '`记录员页面加载失败（${frame.failed.reason}）`'],
    ["return 'loading the narrator view'", "return '正在加载记录员页面'"],
    ["? 'Retry narrator\\'s page' : 'Narrator\\'s page') : 'Overview'", "? '重试加载记录员页面' : '记录员的页面') : '概览'"],
    ["`overview · from the narrator's notes${reason", "`概览 · 来自记录员的笔记${reason"],
    ["'narrator\\'s page · AI-generated'", "'记录员的页面 · 由 AI 生成'"],
];

const AG_ZH_SWARM_HIVE = [
    // COPY_UI is the fallback table. ui(k) still prefers the narrator's copy.
    ...[
        ['team', 'The team', '团队'],
        ['lead', 'Coordinator', '协调者'],
        ['blocked', 'Blocked', '受阻'],
        ['running', 'Running', '运行中'],
        ['planned', 'Planned next', '后续计划'],
        ['done', 'Done', '已完成'],
        ['more', '+{n} more', '另有 {n} 项'],
        ['goal', 'Goal', '目标'],
        ['threads', 'Threads', '任务线程'],
        ['now', 'Now', '当前'],
        ['progress', 'Progress', '进度'],
        ['compare', 'Compare with now', '与当前对比'],
        ['expand', 'Open full timeline', '打开完整时间线'],
        ['none_blocked', 'Nothing blocked', '暂无受阻事项'],
        ['needs', 'Needs you', '需要你处理'],
        ['waiting', 'Waiting on @coordinator', '正在等待 @coordinator'],
        ['stuck', 'Stuck', '受阻'],
        ['none_waiting', 'Nothing waiting', '暂无等待事项'],
        ['none_stuck', 'Nothing stuck', '暂无受阻事项'],
        ['none_needs', 'Nothing needs you', '暂无需要你处理的事项'],
        ['none_running', 'Nothing running', '暂无运行中的任务'],
        ['none_planned', 'Nothing planned', '暂无计划'],
    ].map(([key, english, chinese]) => [`${key}:'${english}'`, `${key}:'${chinese}'`]),
    ...agZhSwarmAttributes([
        ['Search members', '搜索成员', 'placeholder', 'aria-label'],
        ['Filter by worker', '按成员筛选', 'aria-label'],
        ['All workers', '全部成员', 'title'],
        ['Compare then and now', '对比当时与当前', 'aria-label'],
        ['Scrub through progress', '拖动以查看进度', 'aria-label'],
        ['Previous', '上一项', 'aria-label'],
        ['Next', '下一项', 'aria-label'],
        ['Frames', '画面列表', 'aria-label'],
        ['Close', '关闭', 'title', 'aria-label'],
        ['Zoom', '缩放', 'aria-label'],
        ['Zoom out', '缩小', 'title', 'aria-label'],
        ['Zoom in', '放大', 'title', 'aria-label'],
        ['Fit the whole swarm', '显示完整蜂群', 'title', 'aria-label'],
        ['Where each worker is, by thread', '按任务线程显示成员分布', 'aria-label'],
    ]),
    ...agZhSwarmTags([
        ['Coordinator · Working', '协调者 · 运行中'],
        ['Coordinator', '协调者'],
        ['Working', '运行中'],
        ['Waiting', '等待中'],
        ['Done', '已完成'],
        ['Retired', '已退出'],
        ['All', '全部'],
        ['No tasks completed yet.', '暂无已完成的任务。'],
        ['Swarm stalled — no agents working', '蜂群已停滞，当前没有智能体在工作'],
        ['Your swarm is starting', '蜂群正在启动'],
        ['One goal', '一个目标'],
        ['The coordinator splits it into tasks.', '协调者将目标拆成多项任务。'],
        ['Many workers', '多个工作成员'],
        ['Each takes a task, and they run in parallel.', '各成员领取任务并行工作。'],
        ['One board', '一个共享看板'],
        ['Updates land here. You step in only when asked.', '成员在这里发布进展，需要你处理时会提醒。'],
        ['Waiting for the first update', '正在等待首次更新'],
        ['No one is on this thread yet.', '此任务线程暂无成员。'],
        ['Tasks done', '已完成的任务'],
        ['Message just sent', '刚发送的消息'],
        ['Waiting on', '正在等待'],
    ]),
    ["groupHtml('Active', activeWorkers)", "groupHtml('活跃', activeWorkers)"],
    ["groupHtml(sc.finished ? 'Team' : 'Standing by', standbyWorkers)", "groupHtml(sc.finished ? '团队' : '待命', standbyWorkers)"],
    ["x.issue.kind==='stuck' ? 'Stuck' : 'Error'", "x.issue.kind==='stuck' ? '受阻' : '错误'"],
    ['const waitOn = n => `Waiting on @${n}`', 'const waitOn = n => `正在等待 @${n}`'],
    ["live.kind==='thinking' ? 'Thinking' : 'Latest action'", "live.kind==='thinking' ? '正在思考' : '最新操作'"],
    ["x.posts + (x.posts===1?' post':' posts')", '`${x.posts} 条消息`'],
    ["state.o2reelCmp ? 'Hide compare' : ui('compare')", "state.o2reelCmp ? '关闭对比' : ui('compare')"],
    ["on ? 'Hide compare' : 'Compare with now'", "on ? '关闭对比' : '与当前对比'"],
    ["i === F.length - 1 ? 'Now' :", "i === F.length - 1 ? '当前' :"],
    ['${f.done} of ${total} tasks done', '已完成 ${f.done} / ${total} 项任务'],
    ['${f.done} of ${f.total} tasks done', '已完成 ${f.done} / ${f.total} 项任务'],
    ['${allDone} of ${allTot} done', '已完成 ${allDone} / ${allTot}'],
    ["id: '_other', title: 'Other'", "id: '_other', title: '其他'"],
    ["id: '_' + title, title, bees, total: bees.length, done: title === 'Done'",
        "id: '_' + title, title: { Working: '运行中', Waiting: '等待中', Resting: '待命', Done: '已完成' }[title] || title, bees, total: bees.length, done: title === 'Done'"],
    ['>Up next · ${queuedWs.length}<', '>后续计划 · ${queuedWs.length}<'],
    ["running:'Moving', queued:'Not started', done:'Done'", "running:'进行中', queued:'未开始', done:'已完成'"],
    ["r.waiters.size>1 ? `Waiting on ${r.waiters.size}` : 'Waiting'", "r.waiters.size>1 ? `正在等待 ${r.waiters.size} 位成员` : '等待中'"],
    ['Go to #${s.seq} on the Board', '在看板中查看消息 #${s.seq}'],
    ['title="Open @${esc(n)}"', 'title="打开 @${esc(n)}"'],
    ["`Working for @${s.who}` : 'Working', wait: `Waiting on @${s.who}`", "`正在为 @${s.who} 工作` : '运行中', wait: `正在等待 @${s.who}`"],
    ["issue: 'Stuck', done: 'Done', idle: 'Resting', retired: 'Retired', unborn: 'Not started'",
        "issue: '受阻', done: '已完成', idle: '待命', retired: '已退出', unborn: '未开始'"],
    ["lp ? stripLead(lp.x) : 'No posts yet'", "lp ? stripLead(lp.x) : '暂无消息'"],
    ["label: finished?'Done':'In progress'", "label: finished?'已完成':'进行中'"],
];

const AG_ZH_SWARM_ASSETS = new Map([
    ['/', ['text/html', 'data-testid="swarm-board"', AG_ZH_SWARM_HTML]],
    ['/app.js', ['application/javascript', 'Native Swarm Board frontend.', AG_ZH_SWARM_APP]],
    ['/hive.js', ['application/javascript', 'const COPY_UI = {', AG_ZH_SWARM_HIVE]],
]);
const AG_ZH_SWARM_MAX_BYTES = 512 * 1024;

// Bound buffering even when the upstream omits Content-Length. Keep the
// original branch available for unsupported assets and failed decoding.
async function agZhReadSwarmAsset(response) {
    const reader = response.clone().body.getReader();
    const decoder = new TextDecoder('utf-8', { fatal: true });
    let bytes = 0;
    let source = '';
    try {
        for (;;) {
            const { done, value } = await reader.read();
            if (done) return source + decoder.decode();
            bytes += value.byteLength;
            if (bytes > AG_ZH_SWARM_MAX_BYTES) return null;
            source += decoder.decode(value, { stream: true });
        }
    } finally {
        void reader.cancel().catch(() => {});
    }
}

async function agZhTranslateSwarmAsset(response, marker, edits) {
    try {
        const source = await agZhReadSwarmAsset(response);
        if (!source?.includes(marker)) return response;
        let localized = source;
        for (const [from, to] of edits) localized = localized.replaceAll(from, () => to);
        if (localized === source) return response;

        const headers = new Headers(response.headers);
        for (const name of ['content-length', 'etag', 'last-modified', 'accept-ranges', 'digest', 'content-digest', 'repr-digest', 'content-md5']) {
            headers.delete(name);
        }
        const result = new Response(localized, {
            status: response.status,
            statusText: response.statusText,
            headers,
        });
        void response.body.cancel().catch(() => {});
        return result;
    } catch {
        return response;
    }
}

function agZhSwarmResponse(response, frame) {
    if (frame?.protocol !== 'plugin:' || !/^swarm--swarm_board-[1-9]\d{0,4}$/.test(frame.host)) return response;
    const asset = AG_ZH_SWARM_ASSETS.get(frame.pathname);
    if (!asset || response.status !== 200 || !response.body) return response;
    const [mimeType, marker, edits] = asset;
    const headers = response.headers;
    const mime = headers.get('content-type')?.split(';', 1)[0].trim().toLowerCase();
    if (mime !== mimeType || headers.has('content-encoding') || headers.has('content-range') ||
        Number(headers.get('content-length')) > AG_ZH_SWARM_MAX_BYTES) return response;
    return agZhTranslateSwarmAsset(response, marker, edits);
}

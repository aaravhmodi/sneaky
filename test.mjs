// node test.mjs : runs the page's script against a fake DOM and server.
// The check that matters: in incognito, nothing tells Instagram you looked or are typing.
import assert from 'node:assert';
import { readFileSync } from 'node:fs';
import vm from 'node:vm';

const code = readFileSync(new URL('index.html', import.meta.url), 'utf8').split('<script>').pop().split('</script>')[0];
const fake = () => new Proxy(function () {}, {
  get: (t, k) => k in t ? t[k] : k === 'then' ? undefined : (t[k] = fake()),
  apply: () => fake(),
});
const calls = [];
const context = {
  document: Object.assign(fake(), { visibilityState: 'visible', querySelectorAll: () => [],
    getElementById: id => Object.assign(fake(), { children: id === 'today' ? [fake(), fake()] : [],
      value: '', scrollHeight: 0, scrollTop: 0, clientHeight: 0 }) }),
  localStorage: { me: '@me:localhost' }, Blob,
  window: {}, navigator: {}, getSelection: () => ({ removeAllRanges() {}, toString: () => '' }), history: fake(), setInterval: () => 0, setTimeout: () => 1, clearTimeout: () => {}, matchMedia: () => ({ matches: false }),
  fetch: async path => { calls.push(path); return { ok: true, status: 200, json: async () => ({}) }; },
};
vm.createContext(context);
vm.runInContext(code, context);
const js = src => vm.runInContext(src, context);

js(`apply({ rooms: { join: { '!a': { unread_notifications: { notification_count: 1 }, timeline: { events: [
  { type: 'm.room.message', event_id: '$1', sender: '@ig:localhost', origin_server_ts: 1, content: { msgtype: 'm.text', body: 'hi' } },
] } } } } }); current = '!a';`);

await js('autoRead()');
await js('sendTyping(true)');
assert.deepEqual(calls, [], 'incognito must not send receipts or typing');

await js(`markRead('!a')`);
assert.match(calls.pop(), /receipt\/m\.read\/%241$/, 'Mark as read sends the receipt');

js(`const msg = rooms.get('!a').events.get('$1'); rooms.get('!a').unread = 1;`);
await js('tap(msg)');
await js('tap(msg)');
assert.deepEqual(calls, [], 'a double-tap on an unread chat must not react in incognito');
js(`rooms.get('!a').unread = 0;`);
await js('tap(msg)');
await js('tap(msg)');
assert.match(calls.pop(), /send\/m\.reaction/, 'double-tap hearts once read');

context.localStorage.incognito = 'off';
js(`rooms.get('!a').unread = 1; rooms.get('!a').marked = null;`);
await js('autoRead()');
await js('sendTyping(true)');
assert.equal(calls.length, 2, 'normal mode sends both');

js(`apply({ rooms: { join: { '!a': { timeline: { events: [
  { type: 'm.room.message', event_id: '$2', sender: '@evil:localhost', origin_server_ts: 2,
    content: { body: '* forged', 'm.new_content': { body: 'forged' }, 'm.relates_to': { rel_type: 'm.replace', event_id: '$1' } } },
  { type: 'm.room.redaction', event_id: '$3', redacts: '$none', content: {} },
] } } } } })`);
assert.equal(js(`rooms.get('!a').events.get('$1').content.body`), 'hi', 'only the sender can edit a message');
assert.deepEqual([...js(`linkParts('see https://a.co/x?y=1. javascript:alert(1)')`)], ['see ', 'https://a.co/x?y=1', '. javascript:alert(1)'], 'only http links');
const now = new Date(2026, 0, 1, 12);
assert.equal(context.remindTime(false, now), new Date(2026, 0, 1, 20).getTime());
assert.equal(context.remindTime(true, now), new Date(2026, 0, 2, 9).getTime());
js(`apply({ account_data: { events: [{ type: 'sneaky.chats', content: { muted: ['!a'] } }] } })`);
assert.equal(js(`rank('!a')`), 0, 'muted chats sink');
console.log('ok');

context.localStorage.incognito = 'on';
js(`rooms.get('!a').unread = 1; renderChat()`);
assert.equal(JSON.parse(context.localStorage['looked:!a']).id, '$1', 'incognito remembers when you looked');
console.log('ok 2');

context.localStorage.focus = JSON.stringify({ end: 1, mins: 25 });
js('tickFocus()');
assert.equal(context.localStorage.focus, undefined, 'a finished session clears');
assert.deepEqual(JSON.parse(context.localStorage['focus:log']), [{ at: 1, mins: 25 }], 'and is logged');
assert.equal(js('clock(61500)'), '1:02');
console.log('ok 3');

assert.deepEqual(js(`mergeLog([{at:2,mins:1},{at:1,mins:1}], [{at:2,mins:1},{at:3,mins:5}])`).map(x => x.at), [1, 2, 3], 'merging keeps one copy of each session');
console.log('ok 4');

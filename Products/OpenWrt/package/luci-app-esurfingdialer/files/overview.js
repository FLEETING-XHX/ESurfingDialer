'use strict';
'require view';
'require rpc';
'require ui';
'require poll';

var getStatus = rpc.declare({ object: 'esurfingdialer', method: 'get_status', expect: { '': {} } });
var getLogs = rpc.declare({ object: 'esurfingdialer', method: 'get_logs', expect: { '': {} } });
var saveAccount = rpc.declare({ object: 'esurfingdialer', method: 'save_account', params: ['id', 'label', 'username', 'password'], expect: { '': {} } });
var deleteAccount = rpc.declare({ object: 'esurfingdialer', method: 'delete_account', params: ['id'], expect: { '': {} } });
var configure = rpc.declare({ object: 'esurfingdialer', method: 'configure', params: ['active_account', 'enabled', 'daily_restart_enabled', 'start_hour', 'end_hour', 'apply'], expect: { '': {} } });
var switchAccount = rpc.declare({ object: 'esurfingdialer', method: 'switch_account', params: ['id'], expect: { '': {} } });
var action = rpc.declare({ object: 'esurfingdialer', method: 'action', params: ['action'], expect: { '': {} } });
var errors = {
	BUSY: '其他操作正在进行，请稍后重试。', INVALID_LABEL: '请输入不超过 128 字节的账号备注。',
	INVALID_USERNAME: '请输入有效的校园网账号，不支持换行或控制字符。', INVALID_PASSWORD: '密码不能包含换行或控制字符，最长 4096 字节。',
	PASSWORD_REQUIRED: '新账号必须填写密码。', INVALID_ACCOUNT: '账号不存在或尚未保存密码，请刷新页面。',
	ACTIVE_ACCOUNT: '不能删除当前账号，请先切换到其他账号。', TOO_MANY_ACCOUNTS: '最多保存 20 个账号。',
	INVALID_WINDOW: '开始时间必须早于结束时间；暂不支持跨午夜窗口。', ACCOUNT_REQUIRED: '请先添加并选择一个已保存密码的账号。',
	APPLY_FAILED: '配置已保存，但服务应用失败。请检查设备日志后重试。', IO_FAILED: '保存失败，请检查存储空间和文件权限。',
	LOG_UNAVAILABLE: '日志暂不可读取，请稍后刷新。', LOG_LIMIT: '日志目录条目过多，暂时无法读取。'
};
function checked(result) {
	if (!result || !result.ok) throw new Error(errors[result && result.code] || '操作失败，请检查服务是否已安装并刷新页面。');
	return result;
}
function input(id, type, value) { return E('input', { id: id, type: type, value: value || '', class: 'cbi-input-text' }); }
function row(label, node, help) {
	return E('div', { class: 'cbi-value' }, [
		E('label', { class: 'cbi-value-title', for: node.id }, label),
		E('div', { class: 'cbi-value-field' }, [node, help ? E('div', { class: 'cbi-value-description' }, help) : ''])
	]);
}
function hours(id, first, last, value) {
	var select = E('select', { id: id, class: 'cbi-input-select' });
	for (var hour = first; hour <= last; hour++) select.appendChild(E('option', { value: String(hour) }, String(hour).padStart(2, '0') + ':00'));
	select.value = String(value);
	return select;
}

return view.extend({
	load: function() { return getStatus().then(checked); },
	render: function(data) {
		var section = /\/accounts\/?$/.test(window.location.pathname) ? 'accounts' : /\/logs\/?$/.test(window.location.pathname) ? 'logs' : 'settings';
		if (section !== 'settings') { this.handleSave = null; this.handleSaveApply = null; this.handleReset = null; }
		var self = this, readonly = !L.hasViewPermission(), busy = false;
		var notice = E('div', { role: 'status', 'aria-live': 'polite', style: 'min-height:1.5em' });
		var pending = E('p', { role: 'status', 'aria-live': 'polite' });
		var status = E('p', { role: 'status', 'aria-live': 'polite', 'aria-atomic': 'true' });
		var enabled = E('input', { id: 'es-enabled', type: 'checkbox', checked: data.enabled || null });
		var daily = E('input', { id: 'es-daily', type: 'checkbox', checked: data.daily_restart_enabled || null });
		enabled.disabled = daily.disabled = readonly;
		var active = E('select', { id: 'es-account', class: 'cbi-input-select' }, [E('option', { value: '' }, '请选择账号')]);
		(data.accounts || []).forEach(function(account) {
			active.appendChild(E('option', { value: account.id }, account.label + ' · ' + account.username + (account.has_password ? '' : '（缺少密码）')));
		});
		active.value = (data.accounts || []).some(function(a) { return a.id === data.active_account; }) ? data.active_account : '';
		active.disabled = readonly;
		var begin = hours('es-begin', 0, 23, data.start_hour), end = hours('es-end', 1, 24, data.end_hour);
		function windowState() { begin.disabled = end.disabled = readonly || !daily.checked; }
		daily.addEventListener('change', windowState); windowState();
		function updateStatus(current) {
			var phaseStatus = {
				waiting_network: 'waiting_network',
				external_online: 'external_online',
				authorizing: 'authenticating',
				confirming: 'confirming',
				backoff: 'backoff',
				paused: 'paused'
			};
			var state = !current.running ? (current.enabled ? 'fault' : 'stopped') :
				!current.health_fresh ? 'unknown' :
				phaseStatus[current.phase] || (current.phase === 'online' && current.authenticated ? 'authenticated' : 'unknown');
			setStatus(state);
			pending.textContent = current.pending_apply ? '设置已保存，尚未应用。运行中的服务可能仍使用旧设置，请点击“运行与设置”页面底部的“保存并应用”。' : '';
		}
		function setStatus(state) {
			var states = {
				unknown: ['运行状态待确认', '#4b5563', '#f3f4f6'],
				waiting_network: ['等待网络', '#854d0e', '#fef9c3'],
				external_online: ['外网已通', '#166534', '#dcfce7'],
				authenticating: ['认证中', '#854d0e', '#fef9c3'],
				confirming: ['等待心跳确认', '#854d0e', '#fef9c3'],
				backoff: ['等待重试', '#854d0e', '#fef9c3'],
				authenticated: ['已认证', '#166534', '#dcfce7'],
				paused: ['认证暂停', '#991b1b', '#fee2e2'],
				fault: ['故障', '#991b1b', '#fee2e2'],
				stopped: ['已停止', '#4b5563', '#f3f4f6']
			}, selected = states[state];
			status.textContent = selected[0];
			status.setAttribute('data-state', state);
			status.setAttribute('style', 'display:inline-block;font-weight:600;color:' + selected[1]);
		}
		updateStatus(data);
		poll.add(function() { return getStatus().then(checked).then(updateStatus).catch(function() { setStatus('fault'); }); }, 5);
		function dirty() { if (section !== 'settings') return false; return enabled.checked !== !!data.enabled || daily.checked !== !!data.daily_restart_enabled || active.value !== ((data.accounts || []).some(function(a) { return a.id === data.active_account; }) ? data.active_account : '') || begin.value !== String(data.start_hour) || end.value !== String(data.end_hour); }
		function perform(fn, modalError) {
			if (busy || readonly) return Promise.resolve();
			busy = true; notice.textContent = '正在处理，请稍候…';
			document.querySelectorAll('[data-es-mutate]').forEach(function(button) { button.disabled = true; });
			return Promise.resolve().then(fn).then(checked).then(function() {
				ui.hideModal(); window.location.reload();
			}).catch(function(error) {
				(modalError || notice).textContent = error.message;
			}).finally(function() {
				busy = false;
				document.querySelectorAll('[data-es-mutate]').forEach(function(button) { button.disabled = readonly || button.getAttribute('data-es-fixed') === '1'; });
			});
		}
		function button(text, handler, disabled) {
			return E('button', { type: 'button', class: 'cbi-button cbi-button-action', style: 'min-height:44px;margin:4px', 'data-es-mutate': '1', 'data-es-fixed': disabled ? '1' : '0', disabled: (readonly || disabled) || null, click: handler }, text);
		}
		function confirm(title, message, fn) {
			var error = E('p', { role: 'alert' });
			ui.showModal(title, [E('p', {}, message), error, E('div', { class: 'right' }, [button('取消', ui.hideModal), button('确认', function() { return perform(fn, error); })])]);
		}
		function needSaved() {
			if (dirty()) { notice.textContent = '请先用页面底部“保存”或“保存并应用”处理当前设置，再执行账号管理或连接操作。'; return false; }
			return true;
		}
		function edit(account) {
			if (!needSaved()) return;
			var label = input('es-label', 'text', account && account.label), username = input('es-user', 'text', account && account.username), password = input('es-password', 'password', '');
			label.required = username.required = true; label.maxLength = 128; username.maxLength = 256; password.maxLength = 4096;
			password.autocomplete = 'new-password'; username.autocomplete = 'off';
			var error = E('p', { role: 'alert' });
			ui.showModal(account ? '编辑校园网账号' : '添加校园网账号', [
				row('账号备注', label, '例如：主账号、备用账号。'), row('校园网账号', username),
				row('密码', password, account ? '留空保留已保存的密码。密码不会被页面读取或回显。' : '密码保存在设备上的独立受限文件中，不写入 UCI。'),
				account && account.id === data.active_account ? E('p', {}, '保存后不会立即重新连接；请再点击“运行与设置”页面底部的“保存并应用”。') : '', error,
				E('div', { class: 'right' }, [button('取消', ui.hideModal), button('保存账号', function() {
					if (!label.reportValidity() || !username.reportValidity()) return;
					if (!account && !password.value) { error.textContent = errors.PASSWORD_REQUIRED; password.focus(); return; }
					var secret = password.value; password.value = '';
					return perform(function() { return saveAccount(account ? account.id : '', label.value, username.value, secret).finally(function() { secret = ''; }); }, error);
				})])
			]);
			label.focus();
		}
		var table = E('table', { class: 'table cbi-section-table' }, [E('tr', { class: 'tr table-titles' }, [E('th', { class: 'th' }, '备注'), E('th', { class: 'th' }, '校园网账号'), E('th', { class: 'th' }, '状态'), E('th', { class: 'th' }, '操作')])]);
		(data.accounts || []).forEach(function(account) {
			var selected = account.id === data.active_account;
			table.appendChild(E('tr', { class: 'tr' }, [E('td', { class: 'td', 'data-title': '备注' }, account.label), E('td', { class: 'td', 'data-title': '校园网账号', style: 'overflow-wrap:anywhere' }, account.username), E('td', { class: 'td', 'data-title': '状态' }, selected ? '当前账号' : account.has_password ? '密码已保存' : '缺少密码'), E('td', { class: 'td', 'data-title': '操作' }, [
				button('切换并连接', function() {
					if (!needSaved()) return;
					confirm('切换校园网账号', '将退出当前认证进程，再使用“' + account.label + '”连接。设备身份会保留；服务端注销是否成功仍取决于网络。', function() { return switchAccount(account.id); });
				}, selected || !account.has_password),
				account.id !== 'legacy' ? button('编辑', function() { edit(account); }) : '',
				account.id !== 'legacy' ? button('删除', function() {
					if (!needSaved()) return;
					confirm('删除保存的账号', '将删除“' + account.label + '”及其本机保存的密码。', function() { return deleteAccount(account.id); });
				}, selected) : ''
			]) ]));
		});
		if (!(data.accounts || []).length) table.appendChild(E('tr', { class: 'tr' }, [E('td', { class: 'td', colspan: '4' }, '还没有账号，请先添加。') ]));
		function saveSettings(applyNow) {
			var start = Number(begin.value), finish = Number(end.value);
			if (start >= finish) { notice.textContent = errors.INVALID_WINDOW; begin.focus(); return; }
			if (enabled.checked && !active.value) { notice.textContent = errors.ACCOUNT_REQUIRED; active.focus(); return; }
			return perform(function() { return configure(active.value, enabled.checked, daily.checked, start, finish, applyNow); });
		}
		this._saveSettings = saveSettings;
		var logText = E('pre', { id: 'es-logs', tabindex: '0', style: 'width:100%;max-width:100%;min-width:0;height:360px;max-height:60vh;box-sizing:border-box;padding:12px;font:13px/1.6 monospace;white-space:pre;overflow:auto;border:1px solid #d1d5db;border-radius:4px', 'aria-label': '认证日志' });
		var logInfo = E('p', { role: 'status' });
		var autoLogs = E('input', { id: 'es-auto-logs', type: 'checkbox' });
		var logBusy = false;
		var logButton = E('button', { type: 'button', class: 'cbi-button cbi-button-action', style: 'min-height:44px', click: refreshLogs }, '刷新日志');
		function refreshLogs() {
			if (logBusy) return Promise.resolve();
			logBusy = true; logButton.disabled = true;
			return getLogs().then(checked).then(function(logs) {
				logText.textContent = logs.text || '';
				logInfo.textContent = logs.file ? logs.file + (logs.truncated ? ' · 已截取最近内容' : '') : '暂无日志，启动认证后可刷新查看。日志位于临时存储，重启路由器会清空。';
			}).catch(function(error) { logInfo.textContent = error.message; }).finally(function() { logBusy = false; logButton.disabled = false; });
		}
		poll.add(function() { if (section === 'logs' && autoLogs.checked) return refreshLogs(); }, 5);
		if (section === 'logs') refreshLogs();
		var content = [E('h2', {}, 'ESurfingDialer'), E('p', {}, '天翼校园认证 · 每次只启用一个账号。'),
			E('div', { class: 'cbi-section' }, [E('h3', {}, '运行状态'), status,
				button('重启服务', function() { if (needSaved()) confirm('重启服务', '将重启认证服务并重新连接。', function() { return action('reconnect'); }); }, !data.enabled)]),
			E('div', { class: 'cbi-section' }, [E('h3', {}, '认证与自动重启'),
				row('启用认证服务', enabled, '勾选并保存后启动；取消勾选并保存后停止。'), row('当前账号', active),
				row('自动重启认证程序', daily, '沿用核心每日重启策略，不是重启路由器。掉线恢复不受这个开关影响。'),
				row('允许开始时间', begin, '时间窗口使用 UTC+8，程序在窗口内安排重启，并非保证开始时刻立即重启。'),
				row('允许结束时间', end, '结束边界不包含在窗口内；暂不支持跨午夜。'), pending, notice]),
			E('div', { class: 'cbi-section' }, [E('h3', {}, '保存的账号'), E('p', {}, '添加账号不会自动连接。编辑当前账号后请到“运行与设置”保存并应用；切换账号不会重置设备身份。原命令行账号继续保留。'), table, button('添加账号', function() { edit(null); })]),
			E('div', { class: 'cbi-section', style: 'min-width:0;max-width:100%' }, [E('h3', {}, '认证日志'), E('p', {}, '最近200行，最多32 KiB。'), E('div', { style: 'display:flex;align-items:center;flex-wrap:wrap;gap:12px' }, [logButton, E('label', { for: 'es-auto-logs', style: 'display:inline-flex;align-items:center;gap:6px;margin:0' }, [autoLogs, '每5秒自动刷新'])]), logInfo, logText])];
		// Content order: title, introduction, status, settings, accounts, logs.
		var indexes = section === 'accounts' ? [0, 1, 4] : section === 'logs' ? [0, 1, 5] : [0, 1, 2, 3];
		return E('div', {}, indexes.map(function(index) { return content[index]; }));
	},
	handleSaveApply: function() { return this._saveSettings(true); },
	handleSave: function() { return this._saveSettings(true); },
	handleReset: function() { window.location.reload(); }
});

'use strict';
'require view';
'require fs';
'require ui';

var BIND_URL = 'http://' + window.location.hostname + ':9118/';

function runAction(action) {
	return fs.exec('/etc/init.d/owjdxb', [ action ]).then(function(res) {
		if (res.code !== 0)
			ui.addNotification(null, E('p', '操作失败: ' + (res.stderr || res.stdout || ('exit ' + res.code))), 'error');
		return new Promise(function(resolve) { window.setTimeout(resolve, 1500); });
	}).catch(function(err) {
		ui.addNotification(null, E('p', '操作失败: ' + err.message), 'error');
	}).then(function() {
		window.location.reload();
	});
}

function actionButton(label, action, cls) {
	return E('button', {
		'class': 'btn cbi-button ' + cls,
		'style': 'margin-right: 8px;',
		'click': function() { return runAction(action); }
	}, label);
}

return view.extend({
	load: function() {
		return fs.exec('/usr/libexec/jdxb-status', []).catch(function() {
			return { code: 1, stdout: 'stopped', stderr: '' };
		});
	},

	render: function(res) {
		var running = !!res && res.code === 0;

		return E('div', { 'class': 'cbi-map' }, [
			E('h2', {}, '节点小宝'),
			E('div', { 'class': 'cbi-map-descr' }, '远程访问 / 异地组网（owjdxb），管理端口 9118。'),
			E('div', { 'class': 'cbi-section' }, [
				E('div', { 'class': 'cbi-value' }, [
					E('div', { 'class': 'cbi-value-title' }, '运行状态'),
					E('div', { 'class': 'cbi-value-field' }, running ? '运行中' : '未运行')
				]),
				E('div', { 'class': 'cbi-value' }, [
					E('div', { 'class': 'cbi-value-title' }, '绑定 / 管理页面'),
					E('div', { 'class': 'cbi-value-field' }, [
						E('a', { 'href': BIND_URL, 'target': '_blank', 'rel': 'noopener' }, BIND_URL)
					])
				]),
				E('div', { 'class': 'cbi-value' }, [
					E('div', { 'class': 'cbi-value-title' }, '操作'),
					E('div', { 'class': 'cbi-value-field' }, running
						? [ actionButton('重启服务', 'restart', 'cbi-button-apply'), actionButton('停止服务', 'stop', 'cbi-button-reset') ]
						: [ actionButton('启动服务', 'start', 'cbi-button-apply') ])
				]),
				E('div', { 'class': 'cbi-value' }, [
					E('div', { 'class': 'cbi-value-title' }, '说明'),
					E('div', { 'class': 'cbi-value-field' }, '首次使用请打开上面的地址扫码绑定账号；服务开机自动启动。')
				])
			])
		]);
	},

	handleSaveApply: null,
	handleSave: null,
	handleReset: null
});

console.log('Keyword Highlighter background service worker loaded');

// 监听来自 content script 的消息
chrome.runtime.onMessage.addListener((message, sender, sendResponse) => {
  console.log('Received message:', message);
  // TODO: 处理消息
  sendResponse({ received: true });
});

// 监听插件安装事件
chrome.runtime.onInstalled.addListener(() => {
  console.log('Extension installed');
  // TODO: 初始化默认配置
});

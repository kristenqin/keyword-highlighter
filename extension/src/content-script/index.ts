import { extractText } from './extractText';
import { renderHighlights } from './highlightRenderer';

console.log('Keyword Highlighter content script loaded');

// 初始化
function init() {
  const text = extractText();
  // TODO: 发送到云端分析或使用本地词典
  // const keywords = await analyzeText(text);
  // renderHighlights(keywords);
}

// 页面加载完成后执行
if (document.readyState === 'loading') {
  document.addEventListener('DOMContentLoaded', init);
} else {
  init();
}

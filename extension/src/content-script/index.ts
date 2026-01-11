import { extractTextNodes } from './extractText';
import { renderHighlights, clearHighlights } from './highlightRenderer';
import { getDict } from '../storage/localDict';
import { getConfig } from '../storage/config';
import { logger } from '../shared/logger';

/**
 * 防抖计时器
 */
let debounceTimer: ReturnType<typeof setTimeout> | null = null;

/**
 * 高亮页面主函数
 */
async function highlightPage(): Promise<void> {
  try {
    logger.timeStart('Highlight page');

    // 1. 读取配置
    const config = await getConfig();
    if (!config.enabled) {
      logger.debug('Highlighting is disabled');
      clearHighlights();
      return;
    }

    // 2. 读取词典
    const dict = await getDict();
    if (dict.length === 0) {
      logger.debug('Dictionary is empty');
      clearHighlights();
      return;
    }

    // 3. 提取关键词列表
    const keywords = dict.map(entry => entry.word);
    logger.debug(`Highlighting ${keywords.length} keywords`);

    // 4. 清除旧高亮
    clearHighlights();

    // 5. 提取文本节点
    const textNodes = extractTextNodes();
    logger.debug(`Found ${textNodes.length} text nodes`);

    // 6. 渲染高亮
    renderHighlights(textNodes, keywords, config);

    logger.timeEnd('Highlight page');
  } catch (error) {
    logger.error('Failed to highlight page', error);
  }
}

/**
 * 防抖的高亮函数
 */
function debouncedHighlight(delay: number = 300): void {
  if (debounceTimer) {
    clearTimeout(debounceTimer);
  }

  debounceTimer = setTimeout(() => {
    highlightPage();
    debounceTimer = null;
  }, delay);
}

/**
 * 监听存储变化（配置或词典）
 */
chrome.storage.onChanged.addListener((changes, namespace) => {
  if (namespace === 'local') {
    logger.debug('Storage changed, re-highlighting');
    debouncedHighlight();
  }
});

/**
 * 监听来自 popup 的消息
 */
chrome.runtime.onMessage.addListener((message, _sender, sendResponse) => {
  logger.debug('Received message:', message);

  if (message.action === 'highlight') {
    highlightPage();
    sendResponse({ success: true });
  } else if (message.action === 'clear') {
    clearHighlights();
    sendResponse({ success: true });
  }

  return true; // 保持消息通道开放
});

/**
 * 监听 DOM 变化（动态内容）
 */
const observer = new MutationObserver(() => {
  logger.debug('DOM mutated, re-highlighting');
  debouncedHighlight(1000); // 使用更长的延迟避免频繁触发
});

/**
 * 初始化
 */
async function init(): Promise<void> {
  logger.info('Content script loaded');

  // 初始高亮
  await highlightPage();

  // 开始监听 DOM 变化
  observer.observe(document.body, {
    childList: true,
    subtree: true,
  });

  logger.info('Initialization complete');
}

// 页面加载完成后执行
if (document.readyState === 'loading') {
  document.addEventListener('DOMContentLoaded', init);
} else {
  init();
}


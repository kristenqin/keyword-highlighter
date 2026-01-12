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
    console.log('=== [高亮页面] 开始 ===');
    logger.timeStart('Highlight page');

    // 关键修复：在高亮期间断开 MutationObserver，避免死循环
    console.log('[高亮页面] 暂停 DOM 监听器');
    observer.disconnect();

    // 1. 读取配置
    console.log('[高亮页面] 步骤1: 读取配置');
    const config = await getConfig();
    console.log('[高亮页面] 配置:', config);

    if (!config.enabled) {
      console.log('[高亮页面] 高亮已禁用，清除高亮');
      logger.debug('Highlighting is disabled');
      clearHighlights();
      return;
    }

    // 2. 读取词典
    console.log('[高亮页面] 步骤2: 读取词典');
    const dict = await getDict();
    console.log(`[高亮页面] 词典中有 ${dict.length} 个词条:`, dict);

    if (dict.length === 0) {
      console.log('[高亮页面] 词典为空，清除高亮');
      logger.debug('Dictionary is empty');
      clearHighlights();
      return;
    }

    // 3. 提取关键词列表
    console.log('[高亮页面] 步骤3: 提取关键词列表');
    const keywords = dict.map(entry => entry.word);
    console.log('[高亮页面] 要高亮的关键词:', keywords);
    logger.debug(`Highlighting ${keywords.length} keywords`);

    // 4. 清除旧高亮
    console.log('[高亮页面] 步骤4: 清除旧高亮');
    clearHighlights();

    // 5. 提取文本节点
    console.log('[高亮页面] 步骤5: 提取文本节点');
    const textNodes = extractTextNodes();
    console.log(`[高亮页面] 提取到 ${textNodes.length} 个文本节点`);
    logger.debug(`Found ${textNodes.length} text nodes`);

    // 6. 渲染高亮
    console.log('[高亮页面] 步骤6: 渲染高亮');
    renderHighlights(textNodes, keywords, config);

    logger.timeEnd('Highlight page');
    console.log('=== [高亮页面] 结束 ===');
  } catch (error) {
    console.error('[高亮页面] 错误:', error);
    logger.error('Failed to highlight page', error);
  } finally {
    // 关键修复：高亮完成后重新连接 MutationObserver
    console.log('[高亮页面] 恢复 DOM 监听器');
    observer.observe(document.body, {
      childList: true,
      subtree: true,
    });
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
  console.log('=== [初始化] 关键词高亮插件启动 ===');
  logger.info('Content script loaded');

  // 初始高亮
  console.log('[初始化] 执行首次高亮');
  await highlightPage();

  // 开始监听 DOM 变化
  console.log('[初始化] 设置 DOM 变化监听器');
  observer.observe(document.body, {
    childList: true,
    subtree: true,
  });

  logger.info('Initialization complete');
  console.log('=== [初始化] 关键词高亮插件就绪 ===');
}

// 页面加载完成后执行
if (document.readyState === 'loading') {
  document.addEventListener('DOMContentLoaded', init);
} else {
  init();
}


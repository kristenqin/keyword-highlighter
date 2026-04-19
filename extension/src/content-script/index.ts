import { extractTextNodes, extractText } from './extractText';
import { renderHighlights, clearHighlights } from './highlightRenderer';
import { getDict } from '../storage/localDict';
import { getConfig } from '../storage/config';
import { logger } from '../shared/logger';

let debounceTimer: ReturnType<typeof setTimeout> | null = null;

async function highlightPage(): Promise<void> {
  try {
    observer.disconnect();

    const config = await getConfig();
    if (!config.enabled) {
      clearHighlights();
      return;
    }

    const dict = await getDict();
    let keywords: string[] = dict.map(entry => entry.word);

    // 词典为空时，尝试云端自动提取
    if (keywords.length === 0) {
      keywords = await fetchCloudKeywords();
    }

    if (keywords.length === 0) {
      clearHighlights();
      return;
    }

    clearHighlights();
    const textNodes = extractTextNodes();
    renderHighlights(textNodes, keywords, config);
  } catch (error) {
    logger.error('Failed to highlight page', error);
  } finally {
    observer.observe(document.body, { childList: true, subtree: true });
  }
}

async function fetchCloudKeywords(): Promise<string[]> {
  try {
    const text = extractText();
    if (!text || text.length < 50) return [];

    const response = await chrome.runtime.sendMessage({
      action: 'analyzeText',
      text: text.slice(0, 5000), // 限制发送长度
    });

    if (response?.keywords?.length > 0) {
      logger.debug(`Cloud returned ${response.keywords.length} keywords`);
      return response.keywords;
    }
  } catch (e) {
    logger.debug('Cloud analysis unavailable', e);
  }
  return [];
}

async function analyzeAndHighlight(): Promise<number> {
  const keywords = await fetchCloudKeywords();
  if (keywords.length === 0) return 0;

  const config = await getConfig();
  clearHighlights();
  const textNodes = extractTextNodes();
  renderHighlights(textNodes, keywords, config);
  return keywords.length;
}

function debouncedHighlight(delay: number = 300): void {
  if (debounceTimer) clearTimeout(debounceTimer);
  debounceTimer = setTimeout(() => {
    highlightPage();
    debounceTimer = null;
  }, delay);
}

chrome.storage.onChanged.addListener((_changes, namespace) => {
  if (namespace === 'local') {
    debouncedHighlight();
  }
});

chrome.runtime.onMessage.addListener((message, _sender, sendResponse) => {
  if (message.action === 'highlight') {
    highlightPage().then(() => sendResponse({ success: true }));
  } else if (message.action === 'clear') {
    clearHighlights();
    sendResponse({ success: true });
  } else if (message.action === 'analyzeAndHighlight') {
    analyzeAndHighlight().then(count => sendResponse({ count }));
  }
  return true;
});

const observer = new MutationObserver(() => {
  debouncedHighlight(1000);
});

async function init(): Promise<void> {
  logger.info('Content script loaded');
  await highlightPage();
  observer.observe(document.body, { childList: true, subtree: true });
}

if (document.readyState === 'loading') {
  document.addEventListener('DOMContentLoaded', init);
} else {
  init();
}

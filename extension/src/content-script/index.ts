import { extractTextNodes, extractTextNodesFromNodes, extractText, extractParagraphs } from './extractText';
import type { ParagraphInfo } from './extractText';
import { renderHighlights, clearHighlights } from './highlightRenderer';
import { getDict } from '../storage/localDict';
import { getConfig } from '../storage/config';
import { logger } from '../shared/logger';

let debounceTimer: ReturnType<typeof setTimeout> | null = null;

// paragraph_id → keywords cache
let cachedParagraphKeywords: Map<string, string[]> = new Map();
let cloudKeywordsFetched = false;

const observer = new MutationObserver((mutations) => {
  const newNodes: Node[] = [];
  for (const mutation of mutations) {
    for (const node of Array.from(mutation.addedNodes)) {
      if (
        node.nodeType === Node.ELEMENT_NODE &&
        (node as Element).classList?.contains('keyword-highlight')
      ) {
        continue;
      }
      newNodes.push(node);
    }
  }
  if (newNodes.length === 0) return;
  debouncedIncrementalHighlight(newNodes);
});

function safeClear(): void {
  observer.disconnect();
  clearHighlights();
  observer.observe(document.body, { childList: true, subtree: true });
}

async function highlightPage(): Promise<void> {
  try {
    observer.disconnect();

    const config = await getConfig();
    if (!config.enabled) {
      safeClear();
      return;
    }

    const dict = await getDict();
    const localKeywords = dict.map(entry => entry.word);

    if (localKeywords.length > 0) {
      // Local dict: apply globally to all text nodes
      safeClear();
      renderHighlights(extractTextNodes(), localKeywords, config);
      return;
    }

    // Cloud: paragraph-aware analysis
    if (!cloudKeywordsFetched) {
      await fetchAndHighlightParagraphs();
    } else {
      // Re-render from cache
      safeClear();
      const paragraphs = extractParagraphs();
      for (const para of paragraphs) {
        const keywords = cachedParagraphKeywords.get(para.id) ?? [];
        if (keywords.length > 0) {
          renderHighlights(para.textNodes, keywords, config);
        }
      }
    }
  } catch (error) {
    logger.error('Failed to highlight page', error);
  } finally {
    observer.observe(document.body, { childList: true, subtree: true });
  }
}

async function fetchAndHighlightParagraphs(): Promise<void> {
  cloudKeywordsFetched = true;
  cachedParagraphKeywords = new Map();

  const paragraphs = extractParagraphs();
  if (paragraphs.length === 0) return;

  const config = await getConfig();

  try {
    const response = await chrome.runtime.sendMessage({
      action: 'analyzeParagraphs',
      paragraphs: paragraphs.map(p => ({ id: p.id, text: p.text })),
    });

    if (!response?.paragraphs?.length) return;

    // Build cache
    for (const result of response.paragraphs) {
      if (result.keywords?.length > 0) {
        cachedParagraphKeywords.set(result.id, result.keywords);
      }
    }

    logger.debug(`Paragraph analysis: ${cachedParagraphKeywords.size} paragraphs with keywords`);

    // Render per paragraph
    safeClear();
    const paraMap = new Map<string, ParagraphInfo>(paragraphs.map(p => [p.id, p]));
    for (const [pid, keywords] of cachedParagraphKeywords) {
      const para = paraMap.get(pid);
      if (para) renderHighlights(para.textNodes, keywords, config);
    }
  } catch (e) {
    logger.debug('Paragraph analysis unavailable', e);
  }
}

async function analyzeAndHighlight(): Promise<number> {
  cloudKeywordsFetched = false;
  cachedParagraphKeywords = new Map();
  await fetchAndHighlightParagraphs();
  return cachedParagraphKeywords.size;
}

function debouncedHighlight(delay: number = 300): void {
  if (debounceTimer) clearTimeout(debounceTimer);
  debounceTimer = setTimeout(() => {
    highlightPage();
    debounceTimer = null;
  }, delay);
}

let incrementalTimer: ReturnType<typeof setTimeout> | null = null;
let pendingNodes: Node[] = [];

function debouncedIncrementalHighlight(nodes: Node[]): void {
  pendingNodes.push(...nodes);
  if (incrementalTimer) clearTimeout(incrementalTimer);
  incrementalTimer = setTimeout(async () => {
    const toProcess = pendingNodes.splice(0);
    incrementalTimer = null;

    const newText = extractTextNodesFromNodes(toProcess).map(n => n.text).join('');
    if (newText.length > 100) {
      // Substantial new content: re-analyze full page
      cloudKeywordsFetched = false;
      await highlightPage();
      return;
    }

    // Small addition: apply cached keywords
    const dict = await getDict();
    const localKeywords = dict.map(e => e.word);
    const config = await getConfig();

    observer.disconnect();
    const textNodes = extractTextNodesFromNodes(toProcess);

    if (localKeywords.length > 0) {
      renderHighlights(textNodes, localKeywords, config);
    } else if (cachedParagraphKeywords.size > 0) {
      // Use the closest paragraph's keywords
      const allKeywords = Array.from(cachedParagraphKeywords.values()).flat();
      const unique = [...new Set(allKeywords)];
      renderHighlights(textNodes, unique, config);
    }

    observer.observe(document.body, { childList: true, subtree: true });
  }, 500);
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
    safeClear();
    cachedParagraphKeywords = new Map();
    cloudKeywordsFetched = false;
    sendResponse({ success: true });
  } else if (message.action === 'analyzeAndHighlight') {
    analyzeAndHighlight().then(count => sendResponse({ count }));
  } else if (message.action === 'getPageText') {
    sendResponse({ text: extractText() });
  } else if (message.action === 'highlightKeywords') {
    // Legacy: flat keyword list → apply globally
    const keywords: string[] = message.keywords;
    cloudKeywordsFetched = true;
    getConfig().then(config => {
      safeClear();
      renderHighlights(extractTextNodes(), keywords, config);
      sendResponse({ success: true });
    });
  }
  return true;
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

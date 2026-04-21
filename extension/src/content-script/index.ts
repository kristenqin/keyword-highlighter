import { extractTextNodes, extractTextNodesFromNodes, extractText, extractParagraphs } from './extractText';
import type { ParagraphInfo } from './extractText';
import { renderHighlights, clearHighlights } from './highlightRenderer';
import { getDict } from '../storage/localDict';
import { getConfig } from '../storage/config';
import { logger } from '../shared/logger';

let debounceTimer: ReturnType<typeof setTimeout> | null = null;

// Cache uses element references directly — stable across re-renders, no ID matching needed
let cachedHighlights: Array<{ element: Element; keywords: string[] }> = [];
let cloudKeywordsFetched = false;

const observer = new MutationObserver((mutations) => {
  const newNodes: Node[] = [];
  for (const mutation of mutations) {
    for (const node of Array.from(mutation.addedNodes)) {
      // Skip <mark> elements we inserted
      if (node.nodeType === Node.ELEMENT_NODE &&
          (node as Element).classList?.contains('keyword-highlight')) {
        continue;
      }
      // Skip text nodes inside our marks — these are rendering artifacts, not new content
      if (node.nodeType === Node.TEXT_NODE &&
          node.parentElement?.classList?.contains('keyword-highlight')) {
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
      clearHighlights();
      cachedHighlights = [];
      return;
    }

    const dict = await getDict();
    const localKeywords = dict.map(entry => entry.word);

    if (localKeywords.length > 0) {
      clearHighlights();
      cachedHighlights = [];
      renderHighlights(extractTextNodes(), localKeywords, config);
      return;
    }

    if (!cloudKeywordsFetched) {
      await fetchAndHighlightParagraphs();
    } else {
      // Re-render from cache using stored element refs
      clearHighlights();
      for (const { element, keywords } of cachedHighlights) {
        if (!document.body.contains(element)) continue;
        const textNodes = extractTextNodesFromNodes([element]);
        renderHighlights(textNodes, keywords, config);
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
  cachedHighlights = [];

  const paragraphs = extractParagraphs();
  logger.debug(`extractParagraphs found ${paragraphs.length} paragraphs`);
  if (paragraphs.length === 0) return;

  const config = await getConfig();

  try {
    const response = await chrome.runtime.sendMessage({
      action: 'analyzeParagraphs',
      paragraphs: paragraphs.map(p => ({ id: p.id, text: p.text })),
    });

    if (!response?.paragraphs?.length) return;

    // Build id → paragraph map for lookup
    const paraMap = new Map<string, ParagraphInfo>(paragraphs.map(p => [p.id, p]));

    for (const result of response.paragraphs) {
      if (!result.keywords?.length) continue;
      const para = paraMap.get(result.id);
      if (!para) continue;
      // Store element reference (not ID) for stable re-renders
      cachedHighlights.push({ element: para.element, keywords: result.keywords });
    }

    logger.debug(`Rendering ${cachedHighlights.length} paragraphs`);

    // Text node refs from initial extractParagraphs() are still valid —
    // no DOM changes happened during the API call.
    for (const { element, keywords } of cachedHighlights) {
      const para = paraMap.get(element.getAttribute('data-paragraph-id') ?? '');
      if (para) renderHighlights(para.textNodes, keywords, config);
    }
  } catch (e) {
    logger.debug('Paragraph analysis unavailable', e);
  }
}

async function analyzeAndHighlight(): Promise<number> {
  cloudKeywordsFetched = false;
  cachedHighlights = [];
  await fetchAndHighlightParagraphs();
  return cachedHighlights.length;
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

    // Small addition: apply cached keywords to new nodes only
    const dict = await getDict();
    const localKeywords = dict.map(e => e.word);
    const config = await getConfig();
    const textNodes = extractTextNodesFromNodes(toProcess);

    observer.disconnect();
    if (localKeywords.length > 0) {
      renderHighlights(textNodes, localKeywords, config);
    } else if (cachedHighlights.length > 0) {
      const allKeywords = [...new Set(cachedHighlights.flatMap(h => h.keywords))];
      renderHighlights(textNodes, allKeywords, config);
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
    cachedHighlights = [];
    cloudKeywordsFetched = false;
    sendResponse({ success: true });
  } else if (message.action === 'analyzeAndHighlight') {
    analyzeAndHighlight().then(count => sendResponse({ count }));
  } else if (message.action === 'getPageText') {
    sendResponse({ text: extractText() });
  } else if (message.action === 'highlightKeywords') {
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

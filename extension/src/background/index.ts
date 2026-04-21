import { saveConfig, getConfig } from '../storage/config';
import { DEFAULT_HIGHLIGHT_CONFIG, API_URL } from '../shared/constants';

chrome.runtime.onInstalled.addListener(async () => {
  const existing = await getConfig();
  if (!existing || Object.keys(existing).length === 0) {
    await saveConfig(DEFAULT_HIGHLIGHT_CONFIG);
  }
});

chrome.runtime.onMessage.addListener((message, _sender, sendResponse) => {
  if (message.action === 'analyzeText') {
    handleAnalyzeText(message.text).then(sendResponse);
    return true;
  }
  if (message.action === 'analyzeParagraphs') {
    handleAnalyzeParagraphs(message.paragraphs).then(sendResponse);
    return true;
  }
  sendResponse({ received: true });
});

async function handleAnalyzeText(text: string): Promise<{ keywords: string[]; error?: string }> {
  try {
    const response = await fetch(`${API_URL}/analyze`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ text }),
    });
    if (!response.ok) return { keywords: [], error: `API error: ${response.status}` };
    const data = await response.json();
    return { keywords: data.keywords || [] };
  } catch (e) {
    return { keywords: [], error: String(e) };
  }
}

async function handleAnalyzeParagraphs(
  paragraphs: { id: string; text: string }[]
): Promise<{ paragraphs: { id: string; keywords: string[] }[]; error?: string }> {
  try {
    const response = await fetch(`${API_URL}/analyze/paragraphs`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ paragraphs }),
    });
    if (!response.ok) return { paragraphs: [], error: `API error: ${response.status}` };
    const data = await response.json();
    return { paragraphs: data.paragraphs || [] };
  } catch (e) {
    return { paragraphs: [], error: String(e) };
  }
}

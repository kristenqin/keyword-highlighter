import { saveConfig, getConfig } from '../storage/config';
import { DEFAULT_HIGHLIGHT_CONFIG } from '../shared/constants';

chrome.runtime.onInstalled.addListener(async () => {
  const existing = await getConfig();
  // 只在首次安装时写入默认值（升级时保留用户设置）
  if (!existing || Object.keys(existing).length === 0) {
    await saveConfig(DEFAULT_HIGHLIGHT_CONFIG);
  }
});

chrome.runtime.onMessage.addListener((message, _sender, sendResponse) => {
  if (message.action === 'analyzeText') {
    handleAnalyzeText(message.text).then(sendResponse);
    return true; // 保持通道开放等待异步响应
  }
  sendResponse({ received: true });
});

async function handleAnalyzeText(text: string): Promise<{ keywords: string[]; error?: string }> {
  try {
    const { API_URL } = await import('../shared/constants');
    const response = await fetch(`${API_URL}/analyze`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ text }),
    });

    if (!response.ok) {
      return { keywords: [], error: `API error: ${response.status}` };
    }

    const data = await response.json();
    return { keywords: data.keywords || [] };
  } catch (e) {
    return { keywords: [], error: String(e) };
  }
}

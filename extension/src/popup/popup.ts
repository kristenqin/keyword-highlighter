import { getDict, addWord, removeWord } from '../storage/localDict';
import { getConfig, saveConfig } from '../storage/config';

async function init() {
  await loadConfig();
  await loadDict();
  setupEventListeners();
}

async function loadConfig() {
  const config = await getConfig();
  const enabledCheckbox = document.getElementById('enabled') as HTMLInputElement;
  const colorInput = document.getElementById('highlight-color') as HTMLInputElement;
  if (enabledCheckbox) enabledCheckbox.checked = config.enabled;
  if (colorInput) colorInput.value = config.highlightColor;
}

async function loadDict() {
  const dict = await getDict();
  const listEl = document.getElementById('dict-list');
  const countEl = document.getElementById('dict-count');

  if (countEl) countEl.textContent = `词典：${dict.length} 个关键词`;
  if (!listEl) return;

  listEl.innerHTML = '';
  dict.forEach(entry => {
    const li = document.createElement('li');
    li.innerHTML = `
      <span class="dict-word">${entry.word}</span>
      <button class="remove-btn" data-word="${entry.word}">删除</button>
    `;
    listEl.appendChild(li);
  });

  document.querySelectorAll('.remove-btn').forEach(btn => {
    btn.addEventListener('click', async (e) => {
      const word = (e.target as HTMLElement).getAttribute('data-word');
      if (word) {
        await removeWord(word);
        await loadDict();
      }
    });
  });
}

async function sendMessageToCurrentTab(message: any) {
  const [tab] = await chrome.tabs.query({ active: true, currentWindow: true });
  if (tab.id) {
    return chrome.tabs.sendMessage(tab.id, message);
  }
}

function showCloudStatus(msg: string, isError = false) {
  const el = document.getElementById('cloud-status');
  if (!el) return;
  el.textContent = msg;
  el.className = `cloud-status ${isError ? 'error' : 'success'}`;
}

function setupEventListeners() {
  const addBtn = document.getElementById('add-word');
  const wordInput = document.getElementById('word-input') as HTMLInputElement;

  addBtn?.addEventListener('click', async () => {
    const word = wordInput.value.trim();
    if (word) {
      await addWord(word);
      wordInput.value = '';
      await loadDict();
    }
  });

  wordInput?.addEventListener('keypress', async (e) => {
    if (e.key === 'Enter') addBtn?.click();
  });

  const enabledCheckbox = document.getElementById('enabled') as HTMLInputElement;
  enabledCheckbox?.addEventListener('change', async () => {
    const config = await getConfig();
    config.enabled = enabledCheckbox.checked;
    await saveConfig(config);
  });

  const colorInput = document.getElementById('highlight-color') as HTMLInputElement;
  colorInput?.addEventListener('change', async () => {
    const config = await getConfig();
    config.highlightColor = colorInput.value;
    await saveConfig(config);
  });

  document.getElementById('refresh-btn')?.addEventListener('click', () => {
    sendMessageToCurrentTab({ action: 'highlight' });
  });

  document.getElementById('clear-btn')?.addEventListener('click', () => {
    sendMessageToCurrentTab({ action: 'clear' });
  });

  document.getElementById('analyze-btn')?.addEventListener('click', async () => {
    const btn = document.getElementById('analyze-btn') as HTMLButtonElement;
    btn.disabled = true;
    btn.textContent = '分析中…';
    showCloudStatus('正在调用云端分析…');

    try {
      const [tab] = await chrome.tabs.query({ active: true, currentWindow: true });
      if (!tab.id) throw new Error('无法获取当前标签页');

      // 先让 content script 提取页面文本
      let pageText = '';
      try {
        const textResult = await chrome.tabs.sendMessage(tab.id, { action: 'getPageText' });
        pageText = textResult?.text || '';
      } catch {
        showCloudStatus('请先刷新当前页面，再点云端分析', true);
        return;
      }

      if (!pageText || pageText.length < 50) {
        showCloudStatus('页面文本太短，无法分析', true);
        return;
      }

      // 通过 background 调云端 API
      const result = await chrome.runtime.sendMessage({
        action: 'analyzeText',
        text: pageText.slice(0, 5000),
      });

      if (result?.keywords?.length > 0) {
        // 把关键词发给 content script 渲染
        await chrome.tabs.sendMessage(tab.id, {
          action: 'highlightKeywords',
          keywords: result.keywords,
        });
        showCloudStatus(`云端提取了 ${result.keywords.length} 个关键词`);
      } else {
        showCloudStatus('云端未返回关键词，请确认服务已启动', true);
      }
    } catch (e) {
      showCloudStatus('操作失败：' + String(e), true);
    } finally {
      btn.disabled = false;
      btn.textContent = '云端分析';
    }
  });
}

document.addEventListener('DOMContentLoaded', init);


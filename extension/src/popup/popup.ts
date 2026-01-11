import { getDict, addWord, removeWord } from '../storage/localDict';
import { getConfig, saveConfig } from '../storage/config';

// 初始化
async function init() {
  await loadConfig();
  await loadDict();
  setupEventListeners();
}

// 加载配置
async function loadConfig() {
  const config = await getConfig();

  const enabledCheckbox = document.getElementById('enabled') as HTMLInputElement;
  const colorInput = document.getElementById('highlight-color') as HTMLInputElement;

  if (enabledCheckbox) {
    enabledCheckbox.checked = config.enabled;
  }

  if (colorInput) {
    colorInput.value = config.highlightColor;
  }
}

// 加载词典列表
async function loadDict() {
  const dict = await getDict();
  const listEl = document.getElementById('dict-list');
  const countEl = document.getElementById('dict-count');

  // 更新统计
  if (countEl) {
    countEl.textContent = `词典：${dict.length} 个关键词`;
  }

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

  // 为删除按钮添加事件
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

// 发送消息到当前标签页
async function sendMessageToCurrentTab(message: any) {
  const [tab] = await chrome.tabs.query({ active: true, currentWindow: true });
  if (tab.id) {
    chrome.tabs.sendMessage(tab.id, message);
  }
}

// 设置事件监听
function setupEventListeners() {
  // 添加词条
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

  // 回车添加
  wordInput?.addEventListener('keypress', async (e) => {
    if (e.key === 'Enter') {
      addBtn?.click();
    }
  });

  // 启用/禁用开关
  const enabledCheckbox = document.getElementById('enabled') as HTMLInputElement;
  enabledCheckbox?.addEventListener('change', async () => {
    const config = await getConfig();
    config.enabled = enabledCheckbox.checked;
    await saveConfig(config);
  });

  // 颜色选择器
  const colorInput = document.getElementById('highlight-color') as HTMLInputElement;
  colorInput?.addEventListener('change', async () => {
    const config = await getConfig();
    config.highlightColor = colorInput.value;
    await saveConfig(config);
  });

  // 刷新高亮按钮
  const refreshBtn = document.getElementById('refresh-btn');
  refreshBtn?.addEventListener('click', () => {
    sendMessageToCurrentTab({ action: 'highlight' });
  });

  // 清除高亮按钮
  const clearBtn = document.getElementById('clear-btn');
  clearBtn?.addEventListener('click', () => {
    sendMessageToCurrentTab({ action: 'clear' });
  });
}

// 页面加载完成后初始化
document.addEventListener('DOMContentLoaded', init);

import { getDict, addWord, removeWord } from '../storage/localDict';

// 初始化
async function init() {
  await loadDict();
  setupEventListeners();
}

// 加载词典列表
async function loadDict() {
  const dict = await getDict();
  const listEl = document.getElementById('dict-list');
  if (!listEl) return;

  listEl.innerHTML = '';
  dict.forEach(entry => {
    const li = document.createElement('li');
    li.innerHTML = `
      <span>${entry.word}</span>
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

// 设置事件监听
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

  // 回车添加
  wordInput?.addEventListener('keypress', async (e) => {
    if (e.key === 'Enter') {
      addBtn?.click();
    }
  });

  // 开关切换
  const enabledCheckbox = document.getElementById('enabled') as HTMLInputElement;
  enabledCheckbox?.addEventListener('change', () => {
    // TODO: 保存配置
    console.log('Enabled:', enabledCheckbox.checked);
  });
}

// 页面加载完成后初始化
document.addEventListener('DOMContentLoaded', init);

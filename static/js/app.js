/**
 * 员工手册智能问答系统 - 前端交互逻辑
 */

// API 配置
const API_BASE_URL = '';

// 状态管理
let isGenerating = false;
let currentAssistantMessage = null;

// DOM 元素
const chatMessages = document.getElementById('chatMessages');
const userInput = document.getElementById('userInput');
const sendBtn = document.getElementById('sendBtn');
const showSourcesCheckbox = document.getElementById('showSources');
const historyList = document.getElementById('historyList');

// 初始化
document.addEventListener('DOMContentLoaded', () => {
    loadChatHistory();
    userInput.focus();
});

/**
 * 发送消息
 */
async function sendMessage() {
    const query = userInput.value.trim();
    if (!query || isGenerating) return;

    // 清除输入
    userInput.value = '';
    autoResize(userInput);

    // 隐藏欢迎消息
    hideWelcomeMessage();

    // 添加用户消息
    addMessage('user', query);

    // 设置生成状态
    setGenerating(true);

    // 添加助手消息占位
    currentAssistantMessage = addMessage('assistant', '', true);

    try {
        const showSources = showSourcesCheckbox.checked;

        // 使用流式API
        await streamQuery(query, showSources);

        // 保存到历史记录
        saveToHistory(query);

    } catch (error) {
        console.error('Error:', error);
        updateAssistantMessage('抱歉，发生了错误：' + error.message);
    } finally {
        setGenerating(false);
        currentAssistantMessage = null;
    }
}

/**
 * 流式查询
 */
async function streamQuery(query, showSources) {
    const response = await fetch(`${API_BASE_URL}/api/query`, {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
        },
        body: JSON.stringify({
            question: query,
            stream: true,
            show_sources: showSources
        })
    });

    if (!response.ok) {
        throw new Error(`HTTP error! status: ${response.status}`);
    }

    const reader = response.body.getReader();
    const decoder = new TextDecoder();
    let buffer = '';
    let sources = null;

    while (true) {
        const { done, value } = await reader.read();
        if (done) break;

        buffer += decoder.decode(value, { stream: true });

        // 解析 SSE 数据
        const lines = buffer.split('\n');
        buffer = lines.pop() || '';

        for (const line of lines) {
            if (line.startsWith('data: ')) {
                try {
                    const data = JSON.parse(line.slice(6));
                    handleStreamEvent(data);
                } catch (e) {
                    console.error('Failed to parse SSE data:', e);
                }
            }
        }
    }
}

/**
 * 处理流式事件
 */
function handleStreamEvent(event) {
    switch (event.type) {
        case 'sources':
            // 显示来源文档
            if (event.data && event.data.length > 0) {
                addSourcesToMessage(event.data);
            }
            break;

        case 'answer_start':
            // 回答开始
            updateAssistantMessage('');
            break;

        case 'answer_chunk':
            // 回答片段
            appendToAssistantMessage(event.data);
            break;

        case 'answer_end':
            // 回答结束
            break;

        case 'error':
            // 错误
            updateAssistantMessage('错误: ' + event.data);
            break;
    }
}

/**
 * 添加消息到聊天区域
 */
function addMessage(role, content, isStreaming = false) {
    const messageDiv = document.createElement('div');
    messageDiv.className = `message ${role}`;

    const avatar = role === 'user' ? '👤' : '🤖';

    messageDiv.innerHTML = `
        <div class="message-avatar">${avatar}</div>
        <div class="message-content">
            <div class="message-text">${isStreaming ? '<span class="typing-indicator"><span></span><span></span><span></span></span>' : formatContent(content)}</div>
            <div class="message-sources"></div>
        </div>
    `;

    chatMessages.appendChild(messageDiv);
    scrollToBottom();

    return messageDiv;
}

/**
 * 更新助手消息内容
 */
function updateAssistantMessage(content) {
    if (currentAssistantMessage) {
        const textDiv = currentAssistantMessage.querySelector('.message-text');
        if (textDiv) {
            textDiv.innerHTML = formatContent(content);
        }
    }
}

/**
 * 追加内容到助手消息
 */
function appendToAssistantMessage(chunk) {
    if (currentAssistantMessage) {
        const textDiv = currentAssistantMessage.querySelector('.message-text');
        if (textDiv) {
            // 移除打字动画
            const typing = textDiv.querySelector('.typing-indicator');
            if (typing) {
                typing.remove();
            }
            textDiv.innerHTML += formatContent(chunk);
            scrollToBottom();
        }
    }
}

/**
 * 添加来源文档到消息
 */
function addSourcesToMessage(sources) {
    if (currentAssistantMessage) {
        const sourcesDiv = currentAssistantMessage.querySelector('.message-sources');
        if (sourcesDiv) {
            sourcesDiv.innerHTML = `
                <button class="sources-toggle" onclick="toggleSources(this)">
                    📚 查看参考文档 (${sources.length}条)
                </button>
                <div class="sources-content">
                    ${sources.map((s, i) => `
                        <div class="source-item">
                            <span class="source-index">[${i + 1}]</span>
                            ${escapeHtml(s.content)}
                        </div>
                    `).join('')}
                </div>
            `;
        }
    }
}

/**
 * 格式化内容（支持简单的Markdown）
 */
function formatContent(content) {
    if (!content) return '';

    // 转义HTML
    let formatted = escapeHtml(content);

    // 处理换行
    formatted = formatted.replace(/\n/g, '<br>');

    // 处理粗体
    formatted = formatted.replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>');

    // 处理列表项
    formatted = formatted.replace(/^[-•]\s(.+)$/gm, '<li>$1</li>');

    return formatted;
}

/**
 * HTML转义
 */
function escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}

/**
 * 切换来源文档显示
 */
function toggleSources(btn) {
    const content = btn.nextElementSibling;
    content.classList.toggle('show');
    btn.textContent = content.classList.contains('show')
        ? '📚 隐藏参考文档'
        : '📚 查看参考文档';
}

/**
 * 隐藏欢迎消息
 */
function hideWelcomeMessage() {
    const welcome = chatMessages.querySelector('.welcome-message');
    if (welcome) {
        welcome.remove();
    }
}

/**
 * 设置生成状态
 */
function setGenerating(generating) {
    isGenerating = generating;
    sendBtn.disabled = generating;
    userInput.disabled = generating;
}

/**
 * 滚动到底部
 */
function scrollToBottom() {
    chatMessages.scrollTop = chatMessages.scrollHeight;
}

/**
 * 自动调整输入框高度
 */
function autoResize(textarea) {
    textarea.style.height = 'auto';
    textarea.style.height = Math.min(textarea.scrollHeight, 150) + 'px';
}

/**
 * 处理键盘事件
 */
function handleKeyDown(event) {
    if (event.key === 'Enter' && !event.shiftKey) {
        event.preventDefault();
        sendMessage();
    }
}

/**
 * 示例问题点击
 */
function askExample(question) {
    userInput.value = question;
    sendMessage();
}

/**
 * 新对话
 */
function newChat() {
    // 清空聊天区域
    chatMessages.innerHTML = `
        <div class="welcome-message">
            <div class="welcome-icon">🤖</div>
            <h1>员工手册智能问答</h1>
            <p>我是您的企业内部助手，可以回答关于公司规章制度、员工手册等问题。</p>
            <div class="example-questions">
                <p class="example-title">试着问我：</p>
                <button class="example-btn" onclick="askExample('公司员工行为规范有哪些要求？')">
                    公司员工行为规范有哪些要求？
                </button>
                <button class="example-btn" onclick="askExample('请假流程是怎样的？')">
                    请假流程是怎样的？
                </button>
                <button class="example-btn" onclick="askExample('公司有哪些福利待遇？')">
                    公司有哪些福利待遇？
                </button>
            </div>
        </div>
    `;
    userInput.focus();
}

/**
 * 保存到历史记录
 */
function saveToHistory(query) {
    let history = JSON.parse(localStorage.getItem('chatHistory') || '[]');

    // 避免重复
    if (!history.includes(query)) {
        history.unshift(query);
        history = history.slice(0, 10); // 只保留最近10条
        localStorage.setItem('chatHistory', JSON.stringify(history));
        loadChatHistory();
    }
}

/**
 * 加载聊天历史
 */
function loadChatHistory() {
    const history = JSON.parse(localStorage.getItem('chatHistory') || '[]');
    historyList.innerHTML = history.map(q => `
        <li onclick="askExample('${escapeHtml(q)}')">${escapeHtml(q)}</li>
    `).join('');
}

const chatForm = document.getElementById('chatForm');
const messageInput = document.getElementById('messageInput');
const chatBox = document.getElementById('chatBox');
const status = document.getElementById('status');

chatForm.addEventListener('submit', async (event) => {
    event.preventDefault();
    const message = messageInput.value.trim();
    if (!message) return;

    appendMessage('You', message);
    status.textContent = 'Checking message...';
    messageInput.value = '';

    try {
        const response = await fetch('/api/message', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({ message }),
        });
        const data = await response.json();
        appendMessage('System', data.reply, data.flagged);
        status.textContent = data.flagged ? 'Conversation ended and flagged.' : 'Message processed safely.';
    } catch (error) {
        status.textContent = 'Unable to reach the server.';
    }
});

function appendMessage(sender, text, flagged = false) {
    const messageElement = document.createElement('div');
    messageElement.className = `message ${flagged ? 'flagged' : ''}`;
    messageElement.innerHTML = `<strong>${sender}:</strong> <span>${escapeHtml(text)}</span>`;
    chatBox.appendChild(messageElement);
    chatBox.scrollTop = chatBox.scrollHeight;
}

function escapeHtml(text) {
    return text
        .replace(/&/g, '&amp;')
        .replace(/</g, '&lt;')
        .replace(/>/g, '&gt;')
        .replace(/"/g, '&quot;')
        .replace(/'/g, '&#039;');
}

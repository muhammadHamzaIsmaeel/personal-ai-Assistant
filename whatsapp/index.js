/**
 * WhatsApp Web.js Client for Personal AI Assistant
 *
 * Monitors WhatsApp chats and outputs messages as JSON for Python subprocess communication.
 */

const { Client, LocalAuth, MessageMedia } = require('whatsapp-web.js');
const qrcode = require('qrcode-terminal');
const fs = require('fs');
const path = require('path');

// Configuration from environment
const VAULT_PATH = process.env.VAULT_PATH || './personal-ai-assistant-vault';
const MONITORED_CHATS = (process.env.WHATSAPP_MONITORED_CHATS || '').split(',').filter(c => c.trim());
const MEDIA_PATH = path.join(VAULT_PATH, 'Inbox', 'media');

// Ensure media directory exists
if (!fs.existsSync(MEDIA_PATH)) {
    fs.mkdirSync(MEDIA_PATH, { recursive: true });
}

// Initialize client with session persistence
const client = new Client({
    authStrategy: new LocalAuth({
        dataPath: process.env.WHATSAPP_SESSION_PATH || './.wwebjs_auth'
    }),
    puppeteer: {
        headless: true,
        args: [
            '--no-sandbox',
            '--disable-setuid-sandbox',
            '--disable-dev-shm-usage',
            '--disable-accelerated-2d-canvas',
            '--no-first-run',
            '--no-zygote',
            '--single-process',
            '--disable-gpu'
        ]
    }
});

/**
 * Output a JSON message to stdout for Python subprocess to read
 */
function outputMessage(type, data) {
    const message = JSON.stringify({
        type,
        timestamp: new Date().toISOString(),
        ...data
    });
    console.log(message);
}

/**
 * Check if a chat is monitored
 */
function isMonitoredChat(chatName, chatId) {
    // If no chats configured, monitor all
    if (MONITORED_CHATS.length === 0) {
        return true;
    }

    const chatNameLower = (chatName || '').toLowerCase();
    const chatIdLower = (chatId || '').toLowerCase();

    return MONITORED_CHATS.some(monitored => {
        const monitoredLower = monitored.toLowerCase().trim();
        return chatNameLower.includes(monitoredLower) ||
               chatIdLower.includes(monitoredLower);
    });
}

/**
 * Download and save media attachment
 */
async function saveMedia(message) {
    try {
        if (!message.hasMedia) {
            return null;
        }

        const media = await message.downloadMedia();
        if (!media) {
            return null;
        }

        // Generate filename
        const extension = media.mimetype.split('/')[1] || 'bin';
        const filename = `${message.id._serialized.replace(/[^a-zA-Z0-9]/g, '_')}.${extension}`;
        const filepath = path.join(MEDIA_PATH, filename);

        // Save media
        fs.writeFileSync(filepath, media.data, 'base64');

        return {
            filename,
            filepath,
            mimetype: media.mimetype,
            size: media.data.length
        };
    } catch (error) {
        outputMessage('error', {
            error: 'media_download_failed',
            message: error.message,
            message_id: message.id._serialized
        });
        return null;
    }
}

// Event: QR Code for authentication
client.on('qr', (qr) => {
    outputMessage('qr', { qr_data: qr });
    qrcode.generate(qr, { small: true });
});

// Event: Authentication successful
client.on('authenticated', () => {
    outputMessage('status', { status: 'authenticated' });
});

// Event: Authentication failure
client.on('auth_failure', (msg) => {
    outputMessage('error', {
        error: 'auth_failure',
        message: msg
    });
});

// Event: Client ready
client.on('ready', async () => {
    outputMessage('status', { status: 'ready' });

    // Log monitored chats
    if (MONITORED_CHATS.length > 0) {
        outputMessage('config', {
            monitored_chats: MONITORED_CHATS,
            media_path: MEDIA_PATH
        });
    } else {
        outputMessage('config', {
            monitored_chats: 'all',
            media_path: MEDIA_PATH
        });
    }
});

// Event: Disconnected
client.on('disconnected', (reason) => {
    outputMessage('status', {
        status: 'disconnected',
        reason: reason
    });
});

// Event: New message received
client.on('message', async (message) => {
    try {
        // Get chat info
        const chat = await message.getChat();
        const contact = await message.getContact();

        // Check if chat is monitored
        if (!isMonitoredChat(chat.name, chat.id._serialized)) {
            return;
        }

        // Download media if present
        let mediaInfo = null;
        if (message.hasMedia) {
            mediaInfo = await saveMedia(message);
        }

        // Build message data
        const messageData = {
            id: message.id._serialized,
            chat_id: chat.id._serialized,
            chat_name: chat.name || 'Unknown',
            is_group: chat.isGroup,
            sender_id: contact.id._serialized,
            sender_name: contact.pushname || contact.name || contact.number,
            sender_number: contact.number,
            body: message.body,
            timestamp: message.timestamp,
            type: message.type,
            has_media: message.hasMedia,
            media: mediaInfo,
            is_forwarded: message.isForwarded,
            is_reply: message.hasQuotedMsg,
            mentions: message.mentionedIds || []
        };

        // If it's a reply, get quoted message info
        if (message.hasQuotedMsg) {
            try {
                const quotedMsg = await message.getQuotedMessage();
                messageData.quoted_message = {
                    id: quotedMsg.id._serialized,
                    body: quotedMsg.body?.substring(0, 200),
                    sender: quotedMsg.author || quotedMsg.from
                };
            } catch (e) {
                // Ignore errors getting quoted message
            }
        }

        outputMessage('message', messageData);

    } catch (error) {
        outputMessage('error', {
            error: 'message_processing_failed',
            message: error.message,
            message_id: message.id?._serialized
        });
    }
});

// Event: Message created (sent messages)
client.on('message_create', async (message) => {
    // Only process messages sent by us
    if (!message.fromMe) {
        return;
    }

    try {
        const chat = await message.getChat();

        if (!isMonitoredChat(chat.name, chat.id._serialized)) {
            return;
        }

        outputMessage('message_sent', {
            id: message.id._serialized,
            chat_id: chat.id._serialized,
            chat_name: chat.name,
            body: message.body,
            timestamp: message.timestamp
        });
    } catch (error) {
        // Ignore errors for sent messages
    }
});

// Handle graceful shutdown
process.on('SIGINT', async () => {
    outputMessage('status', { status: 'shutting_down' });
    await client.destroy();
    process.exit(0);
});

process.on('SIGTERM', async () => {
    outputMessage('status', { status: 'shutting_down' });
    await client.destroy();
    process.exit(0);
});

// Start the client
outputMessage('status', { status: 'initializing' });
client.initialize().catch((error) => {
    outputMessage('error', {
        error: 'initialization_failed',
        message: error.message
    });
    process.exit(1);
});

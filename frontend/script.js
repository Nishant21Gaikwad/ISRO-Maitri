document.addEventListener('DOMContentLoaded', () => {
    const sessionButton = document.getElementById('session-button');
    const emotionDisplay = document.getElementById('emotion-display');
    const assistantResponse = document.getElementById('assistant-response');

    let statusInterval;

    const emotionMap = {
        happy: '😊 Happy',
        sad: '😔 Sad',
        stress: '😟 Stressed',
        neutral: '😌 Neutral',
        default: '🤔 Analyzing...'
    };

    // --- API Calls ---
    async function startMaitriSession() {
        try {
            const response = await fetch('/start_session', { method: 'POST' });
            return response.ok;
        } catch (error) {
            console.error('Error starting MAITRI session:', error);
            return false;
        }
    }

    async function fetchStatus() {
        try {
            const response = await fetch('/status');
            if (!response.ok) return;
            const data = await response.json();
            if (Object.keys(data).length > 0) {
                 updateUI(data);
            }
        } catch (error) {
            console.error('Error fetching status:', error);
        }
    }

    // --- UI Updates ---
    function updateUI(statusData) {
        const currentEmotion = statusData.fused_emotion || statusData.overall_emotional_state || 'neutral';
        const newEmotionText = emotionMap[currentEmotion] || emotionMap.default;
        
        if (emotionDisplay.textContent !== newEmotionText) {
            emotionDisplay.style.opacity = 0;
            setTimeout(() => {
                emotionDisplay.textContent = newEmotionText;
                emotionDisplay.className = `emotion-${currentEmotion.split('_')[0]}`; // Handle 'stable_neutral'
                emotionDisplay.style.opacity = 1;
            }, 500);
        }

        const newResponse = statusData.maitri_response || "MAITRI is analyzing...";
        if (assistantResponse.textContent !== newResponse) {
            assistantResponse.textContent = newResponse;
        }
    }

    // --- Event Listeners ---
    sessionButton.addEventListener('click', async () => {
        if (!sessionButton.disabled) {
            sessionButton.disabled = true;
            sessionButton.textContent = 'Initializing...';
            const success = await startMaitriSession();
            if (success) {
                sessionButton.textContent = 'Session Active';
                sessionButton.classList.add('active');
                
                statusInterval = setInterval(fetchStatus, 1000); // Poll every second
            } else {
                assistantResponse.textContent = "Error: Could not start backend process.";
                sessionButton.disabled = false;
                sessionButton.textContent = 'Start Session';
            }
        }
    });
});
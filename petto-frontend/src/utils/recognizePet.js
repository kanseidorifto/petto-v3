import axios from 'axios';

const recognitionAPIURL = process.env.VITE_APP_RECOGNITION_API_URL; //'/api';
const backendAPIURL = process.env.VITE_APP_API_URL; // e.g. 'http://localhost:5000/api'

export const recognizePet = async (formData) => {
	const response = await axios.post(`${recognitionAPIURL}/recognize`, formData, {
		headers: {
			'Content-Type': 'multipart/form-data',
		},
	});

	return response.data;
};

export const getRecognitionClasses = async () => {
    const response = await axios.get(`${recognitionAPIURL}/classes`);
    return response.data;
};

export const sendFeedback = async (feedbackData) => {
    // feedbackData: { logId, isConfirmed, correctedLabel }
    const response = await axios.post(`${backendAPIURL}/recognition/feedback`, feedbackData);
    return response.data;
};

export const getUncertainLogs = async () => {
    const response = await axios.get(`${backendAPIURL}/recognition/uncertain`);
    return response.data;
};

export const getRecognitionStats = async () => {
    const response = await axios.get(`${backendAPIURL}/recognition/stats`);
    return response.data;
};

export const verifyLog = async (logId, correctedLabel) => {
    const response = await axios.post(`${backendAPIURL}/recognition/verify`, {
        logId,
        correctedLabel
    });
    return response.data;
};

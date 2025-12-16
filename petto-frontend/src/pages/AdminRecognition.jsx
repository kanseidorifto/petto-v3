import { useState, useEffect } from 'react';
import { getUncertainLogs, verifyLog, getRecognitionClasses, getRecognitionStats } from '../utils/recognizePet';
import { toast } from 'react-toastify';
import { useTranslation } from 'react-i18next';

const AdminRecognition = () => {
    const { t } = useTranslation();
    const [logs, setLogs] = useState([]);
    const [stats, setStats] = useState(null);
    const [loading, setLoading] = useState(true);
    const [availableClasses, setAvailableClasses] = useState([]);

    useEffect(() => {
        fetchData();
    }, []);

    const fetchData = async () => {
        setLoading(true);
        await Promise.all([fetchLogs(), fetchStats(), fetchClasses()]);
        setLoading(false);
    };

    const fetchClasses = async () => {
        try {
            const data = await getRecognitionClasses();
            setAvailableClasses(data.all || []);
        } catch (error) {
            console.error(error);
        }
    };

    const fetchStats = async () => {
        try {
            const data = await getRecognitionStats();
            setStats(data);
        } catch (error) {
            console.error(error);
        }
    };

    const fetchLogs = async () => {
        try {
            const data = await getUncertainLogs();
            setLogs(data);
        } catch (error) {
            console.error(error);
            toast.error(t('admin.recognition.notifications.fetch_error'));
        }
    };

    const handleVerify = async (logId, correctedLabel) => {
        try {
            await verifyLog(logId, correctedLabel);
            toast.success(t('admin.recognition.notifications.verify_success'));
            // Remove the verified log from the list
            setLogs(logs.filter(log => log.id !== logId));
            // Refresh stats
            fetchStats();
        } catch (error) {
            console.error(error);
            toast.error(t('admin.recognition.notifications.verify_error'));
        }
    };

    if (loading) return <div className="p-4">{t('admin.recognition.loading')}</div>;

    return (
        <div className="p-4 max-w-4xl mx-auto">
            <h1 className="text-2xl font-bold mb-4">{t('admin.recognition.title')}</h1>
            
            {stats && (
                <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mb-6">
                    <div className="bg-white p-4 rounded-lg shadow border border-gray-200">
                        <p className="text-sm text-gray-500">{t('admin.recognition.stats.pending')}</p>
                        <p className="text-2xl font-bold text-amber-600">{stats.totalPending}</p>
                    </div>
                    <div className="bg-white p-4 rounded-lg shadow border border-gray-200">
                        <p className="text-sm text-gray-500">{t('admin.recognition.stats.reviewed')}</p>
                        <p className="text-2xl font-bold text-green-600">{stats.totalReviewed}</p>
                    </div>
                    <div className="bg-white p-4 rounded-lg shadow border border-gray-200">
                        <p className="text-sm text-gray-500">{t('admin.recognition.stats.avg_entropy')}</p>
                        <p className="text-2xl font-bold text-blue-600">{stats.averageEntropy.toFixed(3)}</p>
                    </div>
                    <div className="bg-white p-4 rounded-lg shadow border border-gray-200">
                        <p className="text-sm text-gray-500">{t('admin.recognition.stats.user_corrections')}</p>
                        <p className="text-2xl font-bold text-purple-600">{stats.userCorrectionsCount}</p>
                    </div>
                </div>
            )}

            {logs.length === 0 ? (
                <p>{t('admin.recognition.no_logs')}</p>
            ) : (
                <div className="grid gap-4">
                    {logs.map(log => (
                        <LogCard key={log.id} log={log} onVerify={handleVerify} availableClasses={availableClasses} t={t} />
                    ))}
                </div>
            )}
        </div>
    );
};

const LogCard = ({ log, onVerify, availableClasses, t }) => {
    const [correction, setCorrection] = useState('');
    const [isCorrecting, setIsCorrecting] = useState(false);

    const handleConfirm = () => {
        onVerify(log.id, null); // Null means confirmed as is
    };

    const handleSubmitCorrection = () => {
        if (correction.trim()) {
            onVerify(log.id, correction);
        }
    };

    return (
        <div className="border rounded-lg p-4 flex gap-4 bg-white shadow-sm">
            <img src={log.imageUrl} alt="Prediction" className="w-32 h-32 object-cover rounded" />
            <div className="flex-1">
                <div className="flex justify-between items-start">
                    <div>
                        <p className="font-semibold text-lg" title={t('admin.recognition.help.predicted')}>
                            {t('admin.recognition.card.predicted')}: <span className="text-amber-600">{log.predictedLabel}</span>
                        </p>
                        <p className="text-sm text-gray-600 cursor-help" title={t('admin.recognition.help.confidence')}>
                            {t('admin.recognition.card.confidence')}: {(log.confidenceScore * 100).toFixed(1)}%
                        </p>
                        <p className="text-sm text-gray-600 cursor-help" title={t('admin.recognition.help.entropy')}>
                            {t('admin.recognition.card.entropy')}: {log.entropyScore.toFixed(4)}
                        </p>

                        {/* User Feedback Section */}
                        {(log.isUserConfirmed !== null || log.correctedLabel) && (
                            <div className="mt-2 p-2 bg-gray-50 rounded border border-gray-200">
                                <p className="text-xs font-bold text-gray-500 uppercase">{t('admin.recognition.card.user_feedback')}</p>
                                {log.isUserConfirmed ? (
                                    <p className="text-sm text-green-600 font-medium">{t('admin.recognition.card.user_confirmed')}</p>
                                ) : (
                                    <p className="text-sm text-blue-600 font-medium">
                                        {t('admin.recognition.card.user_corrected', { label: log.correctedLabel })}
                                    </p>
                                )}
                            </div>
                        )}
                    </div>
                    <div className="flex flex-col gap-2">
                        {!isCorrecting ? (
                            <>
                                <button 
                                    onClick={handleConfirm}
                                    className="px-3 py-1 bg-green-500 text-white rounded hover:bg-green-600"
                                >
                                    {t('admin.recognition.card.confirm')}
                                </button>
                                <button 
                                    onClick={() => setIsCorrecting(true)}
                                    className="px-3 py-1 bg-red-500 text-white rounded hover:bg-red-600"
                                >
                                    {t('admin.recognition.card.correct')}
                                </button>
                            </>
                        ) : (
                            <div className="flex flex-col gap-2">
                                <input 
                                    type="text" 
                                    list={`breeds-list-${log.id}`}
                                    value={correction}
                                    onChange={(e) => setCorrection(e.target.value)}
                                    placeholder={t('admin.recognition.card.placeholder')}
                                    className="border rounded px-2 py-1"
                                />
                                <datalist id={`breeds-list-${log.id}`}>
                                    {availableClasses.map((cls, idx) => (
                                        <option key={idx} value={cls} />
                                    ))}
                                </datalist>
                                <div className="flex gap-2">
                                    <button 
                                        onClick={handleSubmitCorrection}
                                        className="px-3 py-1 bg-blue-500 text-white rounded hover:bg-blue-600 text-sm"
                                    >
                                        {t('admin.recognition.card.save')}
                                    </button>
                                    <button 
                                        onClick={() => setIsCorrecting(false)}
                                        className="px-3 py-1 bg-gray-300 text-gray-700 rounded hover:bg-gray-400 text-sm"
                                    >
                                        {t('admin.recognition.card.cancel')}
                                    </button>
                                </div>
                            </div>
                        )}
                    </div>
                </div>
            </div>
        </div>
    );
};

export default AdminRecognition;

import Modal from 'react-modal';
import { XMarkIcon } from '@heroicons/react/24/outline';
import { useState, useRef } from 'react';
import { useTranslation } from 'react-i18next';
import { Cropper } from 'react-cropper';
import 'cropperjs/dist/cropper.css';

import { dataUrlToFile } from '../../utils/dataUrlToFile';

import { toast } from 'react-toastify';
import useModal from '../../hooks/useModal';
import { recognizePet, sendFeedback, getRecognitionClasses } from '../../utils/recognizePet';
import { useEffect } from 'react';

Modal.setAppElement('#root');

const RecognizePostModal = ({ modalKey }) => {
	const { t } = useTranslation();
	const { isModalOpen, modalData, close } = useModal(modalKey);

	const [result, setResult] = useState(null);
	const [feedbackSent, setFeedbackSent] = useState(false);
	const [showCorrectionInput, setShowCorrectionInput] = useState(false);
	const [correctedLabel, setCorrectedLabel] = useState('');
    const [availableClasses, setAvailableClasses] = useState([]);
	
	const cropperRef = useRef();

    useEffect(() => {
        if (isModalOpen) {
            getRecognitionClasses().then(data => {
                setAvailableClasses(data.all || []);
            }).catch(console.error);
        }
    }, [isModalOpen]);

	const crop = () => {
		const imageElement = cropperRef?.current;
		const cropper = imageElement?.cropper;
		return cropper?.getCroppedCanvas().toDataURL();
	};

	const closeCurrentModal = () => {
		setResult(null);
		setFeedbackSent(false);
		setShowCorrectionInput(false);
		setCorrectedLabel('');
		close();
	};

	const onSubmit = async () => {
		setResult(null);
		setFeedbackSent(false);
		setShowCorrectionInput(false);
		
		const cropped = crop();
		const formData = new FormData();
		cropped &&
			formData.append(
				'file',
				await dataUrlToFile(cropped, `post-${Math.random(10000000)}.png`, 'image/png'),
			);
		const result = await toast.promise(recognizePet(formData), {
			pending: t('notifications.recognizePet.pending'),
			success: t('notifications.recognizePet.success'),
			error: t('notifications.recognizePet.error'),
		});
		console.log(result);
		setResult(result);
	};

	const handleFeedback = async (isConfirmed) => {
		if (isConfirmed) {
			await submitFeedback(true, null);
		} else {
			setShowCorrectionInput(true);
		}
	};

	const submitCorrection = async () => {
		if (!correctedLabel.trim()) return;
		await submitFeedback(false, correctedLabel);
	};

	const submitFeedback = async (isConfirmed, label) => {
		if (result?.logId) {
			try {
				await sendFeedback({
					logId: result.logId,
					isConfirmed: isConfirmed,
					correctedLabel: label
				});
				// toast.success("Thank you for your feedback!");
				setFeedbackSent(true);
				setShowCorrectionInput(false);
			} catch (error) {
				console.error(error);
				toast.error("Failed to submit feedback.");
			}
		}
	};

	return (
		<Modal
			closeTimeoutMS={250}
			isOpen={isModalOpen}
			onAfterOpen={() => (document.body.style.overflow = 'hidden')}
			onAfterClose={() => (document.body.style.overflow = 'unset')}
			onRequestClose={close}
			className={'mx-auto w-fit my-auto p-4'}
			contentLabel="Recognize pet modal">
			<div className="flex bg-white flex-col p-6 space-y-4 border rounded-md border-amber-500 z-20 &[ReactModal__Overlay--after-open:translate-y-0]">
				<div className="flex items-center justify-between">
					<p className="text-xl text-amber-500">{t('post.recognizePostModal.title')}</p>
					<button type="button" onClick={closeCurrentModal}>
						<XMarkIcon className="w-6 h-6 text-black" />
					</button>
				</div>
				<div className="flex flex-col items-center gap-4 text-center">
					<div>
						<Cropper
							src={modalData?.picUrl}
							className="max-w-[20rem] md:max-w-[24rem] xl:max-w-[32rem] 2xl:max-w-[60rem]"
							// style={{ maxWidth: '512px', height: 'auto' }}
							autoCropArea={0.9}
							responsive={true}
							aspectRatio={1}
							viewMode={2}
							guides={false}
							ref={cropperRef}
						/>
					</div>

					{result && (
						<div className="flex flex-col items-center gap-2">
							<div className="flex items-center gap-1 text-lg leading-none">
								{t('post.recognizePostModal.result')} -
								<div className="flex flex-wrap gap-1">
									<span className="px-2 py-1 text-xl font-semibold text-white border rounded-lg bg-amber-500">
										{result.species}
									</span>
									{result.breed ? (
										<span className="px-2 py-1 text-xl font-semibold text-white border rounded-lg bg-amber-500">
											{result.breed}
										</span>
									) : (
										<></>
									)}
								</div>
							</div>

							{result.logId && !feedbackSent && !showCorrectionInput && (
								<div className="flex flex-col items-center gap-2 mt-2 p-2 border-t border-gray-200 w-full">
                                    <p className="text-xs text-gray-500 italic max-w-xs text-center">
                                        {t('post.recognizePostModal.feedback.hint')}
                                    </p>
									<p className="text-sm text-gray-600">{t('post.recognizePostModal.feedback.question')}</p>
									<div className="flex gap-2">
										<button 
											onClick={() => handleFeedback(true)}
											className="px-3 py-1 text-sm text-white bg-green-500 rounded hover:bg-green-600"
										>
											{t('post.recognizePostModal.feedback.yes')}
										</button>
										<button 
											onClick={() => handleFeedback(false)}
											className="px-3 py-1 text-sm text-white bg-red-500 rounded hover:bg-red-600"
										>
											{t('post.recognizePostModal.feedback.no')}
										</button>
									</div>
								</div>
							)}

							{showCorrectionInput && (
								<div className="flex flex-col items-center gap-2 mt-2 p-2 border-t border-gray-200 w-full">
									<p className="text-sm text-gray-600">{t('post.recognizePostModal.feedback.correction_prompt')}</p>
									<input 
										type="text" 
                                        list="breeds-list"
										className="border rounded px-2 py-1 w-full max-w-xs"
										value={correctedLabel}
										onChange={(e) => setCorrectedLabel(e.target.value)}
										placeholder={t('post.recognizePostModal.feedback.correction_placeholder')}
									/>
                                    <datalist id="breeds-list">
                                        {availableClasses.map((cls, idx) => (
                                            <option key={idx} value={cls} />
                                        ))}
                                    </datalist>
									<div className="flex gap-2">
										<button 
											onClick={submitCorrection}
											className="px-3 py-1 text-sm text-white bg-blue-500 rounded hover:bg-blue-600"
										>
											{t('post.recognizePostModal.feedback.submit')}
										</button>
										<button 
											onClick={() => setShowCorrectionInput(false)}
											className="px-3 py-1 text-sm text-gray-600 bg-gray-200 rounded hover:bg-gray-300"
										>
											{t('post.recognizePostModal.feedback.cancel')}
										</button>
									</div>
								</div>
							)}
							
							{feedbackSent && (
								<p className="text-sm text-green-600 mt-2 text-center">
                                    {t('post.recognizePostModal.feedback.success', { label: correctedLabel || result.breed || result.species })}
                                </p>
							)}
						</div>
					)}
					<button
						onClick={onSubmit}
						className="py-2.5 px-3 text-white font-semibold leading-none border rounded-xl border-violet-700 bg-violet-600">
						{t('post.recognizePostModal.recognize')}
					</button>
				</div>
			</div>
		</Modal>
	);
};

export default RecognizePostModal;

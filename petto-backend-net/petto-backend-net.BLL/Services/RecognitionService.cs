using System;
using System.Threading.Tasks;
using petto_backend_net.BLL.DTO.Recognition;
using petto_backend_net.BLL.Interfaces;
using petto_backend_net.DAL.Interfaces;
using petto_backend_net.BLL.Exceptions;
using petto_backend_net.DAL.Entities;

namespace petto_backend_net.BLL.Services;

public class RecognitionService : IRecognitionService
{
    private readonly IRecognitionLogRepository _recognitionLogRepository;

    public RecognitionService(IRecognitionLogRepository recognitionLogRepository)
    {
        _recognitionLogRepository = recognitionLogRepository;
    }

    public async Task AddFeedbackAsync(RecognitionFeedbackDTO feedbackDto)
    {
        var log = await _recognitionLogRepository.GetById(feedbackDto.LogId);
        if (log == null)
        {
            throw new NotFoundException("RecognitionLog", feedbackDto.LogId);
        }

        log.IsUserConfirmed = feedbackDto.IsConfirmed;
        if (!feedbackDto.IsConfirmed && !string.IsNullOrEmpty(feedbackDto.CorrectedLabel))
        {
            log.CorrectedLabel = feedbackDto.CorrectedLabel;
        }
        
        await _recognitionLogRepository.Update(log);
    }

    public async Task<Guid> AddLogAsync(RecognitionResultDTO resultDto)
    {
        var log = new RecognitionLog
        {
            ImageUrl = resultDto.ImageUrl,
            PredictedLabel = resultDto.PredictedLabel,
            ConfidenceScore = resultDto.ConfidenceScore,
            EntropyScore = resultDto.EntropyScore,
            CreatedAt = DateTime.UtcNow,
            IsReviewed = false,
            IsUsedForRetraining = false
        };

        await _recognitionLogRepository.Add(log);
        return log.Id;
    }
}

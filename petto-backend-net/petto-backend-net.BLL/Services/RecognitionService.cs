using System;
using System.Collections.Generic;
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

    public async Task<IEnumerable<RecognitionLog>> GetUncertainLogsAsync(float entropyThreshold = 0.5f, int count = 10)
    {
        return await _recognitionLogRepository.GetUncertainLogsAsync(entropyThreshold, count);
    }

    public async Task VerifyLogAsync(Guid logId, string? correctedLabel)
    {
        var log = await _recognitionLogRepository.GetById(logId);
        if (log == null)
        {
            throw new NotFoundException("RecognitionLog", logId);
        }

        log.IsReviewed = true;
        if (!string.IsNullOrEmpty(correctedLabel))
        {
            log.CorrectedLabel = correctedLabel;
        }
        
        await _recognitionLogRepository.Update(log);
    }

    public async Task<RecognitionStatsDTO> GetStatsAsync(float entropyThreshold = 0.5f)
    {
        var stats = await _recognitionLogRepository.GetStatsAsync(entropyThreshold);
        return new RecognitionStatsDTO
        {
            TotalPending = stats.totalPending,
            TotalReviewed = stats.totalReviewed,
            AverageConfidence = stats.avgConf,
            AverageEntropy = stats.avgEntropy,
            UserCorrectionsCount = stats.userCorrections
        };
    }
}

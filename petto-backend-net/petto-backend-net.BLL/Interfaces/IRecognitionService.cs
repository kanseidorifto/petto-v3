using System.Collections.Generic;
using System.Threading.Tasks;
using petto_backend_net.BLL.DTO.Recognition;
using petto_backend_net.DAL.Entities;

namespace petto_backend_net.BLL.Interfaces;

public interface IRecognitionService
{
    Task AddFeedbackAsync(RecognitionFeedbackDTO feedbackDto);
    Task<Guid> AddLogAsync(RecognitionResultDTO resultDto);
    Task<IEnumerable<RecognitionLog>> GetUncertainLogsAsync(float entropyThreshold = 0.5f, int count = 10);
    Task VerifyLogAsync(Guid logId, string? correctedLabel);
    Task<RecognitionStatsDTO> GetStatsAsync(float entropyThreshold = 0.5f);
}

using System.Threading.Tasks;
using petto_backend_net.BLL.DTO.Recognition;

namespace petto_backend_net.BLL.Interfaces;

public interface IRecognitionService
{
    Task AddFeedbackAsync(RecognitionFeedbackDTO feedbackDto);
    Task<Guid> AddLogAsync(RecognitionResultDTO resultDto);
}

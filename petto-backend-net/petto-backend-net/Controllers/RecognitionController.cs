using Microsoft.AspNetCore.Mvc;
using petto_backend_net.BLL.DTO.Recognition;
using petto_backend_net.BLL.Interfaces;
using System.Threading.Tasks;

namespace petto_backend_net.Controllers
{
    [Route("api/[controller]")]
    [ApiController]
    public class RecognitionController : ControllerBase
    {
        private readonly IRecognitionService _recognitionService;

        public RecognitionController(IRecognitionService recognitionService)
        {
            _recognitionService = recognitionService;
        }

        [HttpPost("feedback")]
        public async Task<IActionResult> AddFeedback([FromBody] RecognitionFeedbackDTO feedbackDto)
        {
            await _recognitionService.AddFeedbackAsync(feedbackDto);
            return Ok();
        }

        [HttpPost("log")]
        public async Task<IActionResult> AddLog([FromBody] RecognitionResultDTO resultDto)
        {
            var id = await _recognitionService.AddLogAsync(resultDto);
            return Ok(new { Id = id });
        }
    }
}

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

        [HttpGet("uncertain")]
        public async Task<IActionResult> GetUncertainLogs([FromQuery] float entropyThreshold = 0.5f, [FromQuery] int count = 10)
        {
            var logs = await _recognitionService.GetUncertainLogsAsync(entropyThreshold, count);
            return Ok(logs);
        }

        [HttpGet("stats")]
        public async Task<IActionResult> GetStats([FromQuery] float entropyThreshold = 0.5f)
        {
            var stats = await _recognitionService.GetStatsAsync(entropyThreshold);
            return Ok(stats);
        }

        [HttpPost("verify")]
        public async Task<IActionResult> VerifyLog([FromBody] VerifyLogDTO verifyDto)
        {
            await _recognitionService.VerifyLogAsync(verifyDto.LogId, verifyDto.CorrectedLabel);
            return Ok();
        }
    }
}

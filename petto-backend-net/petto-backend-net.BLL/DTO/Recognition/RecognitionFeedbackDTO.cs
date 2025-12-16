using System;

namespace petto_backend_net.BLL.DTO.Recognition;

public class RecognitionFeedbackDTO
{
    public Guid LogId { get; set; }
    public bool IsConfirmed { get; set; }
    public string? CorrectedLabel { get; set; }
}

using System;

namespace petto_backend_net.BLL.DTO.Recognition;

public class RecognitionResultDTO
{
    public string ImageUrl { get; set; }
    public string PredictedLabel { get; set; }
    public float ConfidenceScore { get; set; }
    public float EntropyScore { get; set; }
}

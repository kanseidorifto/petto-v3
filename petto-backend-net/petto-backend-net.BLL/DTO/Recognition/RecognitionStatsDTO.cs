namespace petto_backend_net.BLL.DTO.Recognition;

public class RecognitionStatsDTO
{
    public int TotalPending { get; set; }
    public int TotalReviewed { get; set; }
    public double AverageConfidence { get; set; }
    public double AverageEntropy { get; set; }
    public int UserCorrectionsCount { get; set; }
}

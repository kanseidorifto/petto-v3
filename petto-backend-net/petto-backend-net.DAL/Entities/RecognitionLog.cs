using System;
using System.ComponentModel.DataAnnotations;

namespace petto_backend_net.DAL.Entities;

public class RecognitionLog
{
    [Key]
    public Guid Id { get; set; }
    public string ImageUrl { get; set; } // Path to photo
    public string PredictedLabel { get; set; } // Model prediction (e.g., "Dog")
    public float ConfidenceScore { get; set; } // Confidence (Max Probability)
    public float EntropyScore { get; set; }    // Uncertainty (for Active Learning)
    
    // Feedback from user
    public bool? IsUserConfirmed { get; set; } // True - confirmed, False - corrected
    public string? CorrectedLabel { get; set; } // If corrected, what is the correct label
    
    public bool IsReviewed { get; set; } // Checked by moderator/admin
    public bool IsUsedForRetraining { get; set; } = false; // To avoid using twice
    
    public DateTime CreatedAt { get; set; } = DateTime.UtcNow;
}

using System;

namespace petto_backend_net.BLL.DTO.Recognition;

public class VerifyLogDTO
{
    public Guid LogId { get; set; }
    public string? CorrectedLabel { get; set; }
}

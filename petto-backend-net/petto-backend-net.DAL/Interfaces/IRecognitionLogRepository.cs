using System;
using System.Collections.Generic;
using System.Threading.Tasks;
using petto_backend_net.DAL.Entities;

namespace petto_backend_net.DAL.Interfaces;

public interface IRecognitionLogRepository : IGenericRepository<RecognitionLog, Guid>
{
    Task<IEnumerable<RecognitionLog>> GetUncertainLogsAsync(float entropyThreshold, int count);
    Task<(int totalPending, int totalReviewed, double avgConf, double avgEntropy, int userCorrections)> GetStatsAsync(float entropyThreshold);
}

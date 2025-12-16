using System;
using System.Collections.Generic;
using System.Linq;
using System.Threading.Tasks;
using Microsoft.EntityFrameworkCore;
using petto_backend_net.DAL.Entities;
using petto_backend_net.DAL.Interfaces;

namespace petto_backend_net.DAL.Repositories;

public class RecognitionLogRepository : GenericRepository<RecognitionLog, Guid>, IRecognitionLogRepository
{
    public RecognitionLogRepository(AppDbContext dbContext) : base(dbContext)
    {
    }

    public async Task<IEnumerable<RecognitionLog>> GetUncertainLogsAsync(float entropyThreshold, int count)
    {
        return await DbSet
            .Where(l => !l.IsReviewed && (l.EntropyScore > entropyThreshold || l.IsUserConfirmed == false))
            .OrderByDescending(l => l.EntropyScore)
            .Take(count)
            .ToListAsync();
    }

    public async Task<(int totalPending, int totalReviewed, double avgConf, double avgEntropy, int userCorrections)> GetStatsAsync(float entropyThreshold)
    {
        var pendingLogs = DbSet.Where(l => !l.IsReviewed && (l.EntropyScore > entropyThreshold || l.IsUserConfirmed == false));

        var totalPending = await pendingLogs.CountAsync();
        var totalReviewed = await DbSet.CountAsync(l => l.IsReviewed);
        
        var avgConf = await pendingLogs.AnyAsync() ? await pendingLogs.AverageAsync(l => l.ConfidenceScore) : 0;
        var avgEntropy = await pendingLogs.AnyAsync() ? await pendingLogs.AverageAsync(l => l.EntropyScore) : 0;
        
        var userCorrections = await DbSet.CountAsync(l => !l.IsReviewed && l.IsUserConfirmed == false);

        return (totalPending, totalReviewed, avgConf, avgEntropy, userCorrections);
    }
}

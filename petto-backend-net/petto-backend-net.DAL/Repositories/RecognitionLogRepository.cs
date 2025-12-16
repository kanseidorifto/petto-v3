using System;
using petto_backend_net.DAL.Entities;
using petto_backend_net.DAL.Interfaces;

namespace petto_backend_net.DAL.Repositories;

public class RecognitionLogRepository : GenericRepository<RecognitionLog, Guid>, IRecognitionLogRepository
{
    public RecognitionLogRepository(AppDbContext dbContext) : base(dbContext)
    {
    }
}

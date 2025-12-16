using System;
using petto_backend_net.DAL.Entities;

namespace petto_backend_net.DAL.Interfaces;

public interface IRecognitionLogRepository : IGenericRepository<RecognitionLog, Guid>
{
}

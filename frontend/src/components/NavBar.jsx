import { useAuth } from '../context/AuthContext';
import { useNavigate } from 'react-router-dom';

export default function NavBar() {
  const { user, logout } = useAuth();
  const navigate = useNavigate();

  const handleLogout = () => {
    logout();
    navigate("/");
  };

  return (
    <header className="bg-white border-b border-gray-200 px-6 py-3 flex items-center justify-between shrink-0">
      <div className="flex flex-col">
        <div className="text-xl font-bold tracking-tight text-gray-900">
          Veri<span className="text-green-600">Fasal</span>
        </div>
        <div className="text-xs font-semibold uppercase tracking-wider text-gray-500">
          {user?.role === 'reviewer' ? 'Claims Dashboard' : 'Crop Insurance Corroboration'}
        </div>
      </div>
      {user && (
        <div className="flex items-center gap-4">
          <div className="text-sm font-medium text-gray-700">
            {user.display_name} <span className="text-gray-400 font-normal">({user.role})</span>
          </div>
          <button 
            onClick={handleLogout}
            className="text-sm font-medium text-gray-500 hover:text-gray-900 transition-colors"
          >
            Log Out
          </button>
        </div>
      )}
    </header>
  );
}

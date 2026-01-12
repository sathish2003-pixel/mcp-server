import React, { useEffect, useState } from 'react';
import { Server, Circle, Zap, Package, AlertCircle, RefreshCw } from 'lucide-react';
import { api } from '../services/api';

interface MCPServer {
  id: string;
  description: string;
  enabled: boolean;
  connected: boolean;
  tool_count: number;
}

interface ServerManagerProps {
  isOpen: boolean;
  onClose: () => void;
}

export const ServerManager: React.FC<ServerManagerProps> = ({ isOpen, onClose }) => {
  const [servers, setServers] = useState<Record<string, MCPServer>>({});
  const [loading, setLoading] = useState(false);
  const [toggling, setToggling] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [stats, setStats] = useState({ total: 0, enabled: 0, connected: 0 });

  const fetchServers = async () => {
    setLoading(true);
    setError(null);
    try {
      const data = await api.getMCPServers();
      setServers(data.servers);
      setStats({
        total: data.total_servers,
        enabled: data.enabled_servers,
        connected: data.connected_servers,
      });
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to fetch servers');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    if (isOpen) {
      fetchServers();
    }
  }, [isOpen]);

  const handleToggle = async (serverId: string, currentlyEnabled: boolean) => {
    setToggling(serverId);
    setError(null);
    try {
      if (currentlyEnabled) {
        await api.disableMCPServer(serverId);
      } else {
        await api.enableMCPServer(serverId);
      }
      await fetchServers();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to toggle server');
    } finally {
      setToggling(null);
    }
  };

  if (!isOpen) return null;

  return (
    <div className="fixed inset-0 bg-black/50 flex items-center justify-center z-50 backdrop-blur-sm">
      <div className="bg-white dark:bg-neutral-800 rounded-2xl shadow-2xl w-full max-w-2xl mx-4 max-h-[80vh] overflow-hidden flex flex-col">
        {/* Header */}
        <div className="px-6 py-4 border-b border-gray-200 dark:border-neutral-700 bg-gradient-to-r from-orange-50 to-red-50 dark:from-orange-900/20 dark:to-red-900/20">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-3">
              <div className="w-10 h-10 rounded-xl bg-gradient-to-br from-orange-500 to-red-500 flex items-center justify-center shadow-lg">
                <Server className="w-5 h-5 text-white" />
              </div>
              <div>
                <h2 className="text-xl font-bold text-gray-900 dark:text-white">
                  MCP Servers
                </h2>
                <p className="text-xs text-gray-500 dark:text-neutral-400">
                  Manage your Model Context Protocol servers
                </p>
              </div>
            </div>
            <button
              onClick={onClose}
              className="p-2 hover:bg-white/50 dark:hover:bg-neutral-700/50 rounded-lg transition-colors"
            >
              <svg className="w-5 h-5 text-gray-500" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
              </svg>
            </button>
          </div>

          {/* Stats */}
          <div className="mt-4 grid grid-cols-3 gap-3">
            <div className="bg-white dark:bg-neutral-700/50 rounded-lg px-3 py-2">
              <div className="text-xs text-gray-500 dark:text-neutral-400 font-medium">Total</div>
              <div className="text-lg font-bold text-gray-900 dark:text-white">{stats.total}</div>
            </div>
            <div className="bg-white dark:bg-neutral-700/50 rounded-lg px-3 py-2">
              <div className="text-xs text-gray-500 dark:text-neutral-400 font-medium">Enabled</div>
              <div className="text-lg font-bold text-orange-600 dark:text-orange-400">{stats.enabled}</div>
            </div>
            <div className="bg-white dark:bg-neutral-700/50 rounded-lg px-3 py-2">
              <div className="text-xs text-gray-500 dark:text-neutral-400 font-medium">Connected</div>
              <div className="text-lg font-bold text-green-600 dark:text-green-400">{stats.connected}</div>
            </div>
          </div>
        </div>

        {/* Error banner */}
        {error && (
          <div className="px-6 py-3 bg-red-50 dark:bg-red-900/20 border-b border-red-200 dark:border-red-800/50">
            <div className="flex items-center gap-2 text-red-700 dark:text-red-300 text-sm">
              <AlertCircle className="w-4 h-4" />
              <span>{error}</span>
            </div>
          </div>
        )}

        {/* Server list */}
        <div className="flex-1 overflow-y-auto p-6">
          {loading ? (
            <div className="flex items-center justify-center py-12">
              <RefreshCw className="w-8 h-8 text-orange-500 animate-spin" />
            </div>
          ) : (
            <div className="space-y-3">
              {Object.entries(servers).map(([serverId, server]) => (
                <ServerCard
                  key={serverId}
                  server={server}
                  onToggle={handleToggle}
                  isToggling={toggling === serverId}
                />
              ))}
            </div>
          )}
        </div>

        {/* Footer */}
        <div className="px-6 py-4 border-t border-gray-200 dark:border-neutral-700 bg-gray-50 dark:bg-neutral-900/50">
          <div className="flex items-center justify-between">
            <button
              onClick={fetchServers}
              disabled={loading}
              className="flex items-center gap-2 px-4 py-2 text-sm font-medium text-gray-700 dark:text-neutral-300 hover:bg-white dark:hover:bg-neutral-700 rounded-lg transition-colors disabled:opacity-50"
            >
              <RefreshCw className={`w-4 h-4 ${loading ? 'animate-spin' : ''}`} />
              Refresh
            </button>
            <button
              onClick={onClose}
              className="px-4 py-2 text-sm font-medium bg-orange-500 hover:bg-orange-600 text-white rounded-lg transition-colors"
            >
              Close
            </button>
          </div>
        </div>
      </div>
    </div>
  );
};

interface ServerCardProps {
  server: MCPServer;
  onToggle: (serverId: string, currentlyEnabled: boolean) => void;
  isToggling: boolean;
}

const ServerCard: React.FC<ServerCardProps> = ({ server, onToggle, isToggling }) => {
  const getStatusColor = () => {
    if (!server.enabled) return 'text-gray-400 dark:text-neutral-500';
    if (server.connected) return 'text-green-500';
    return 'text-yellow-500';
  };

  const getStatusText = () => {
    if (!server.enabled) return 'Disabled';
    if (server.connected) return 'Connected';
    return 'Connecting...';
  };

  return (
    <div className="bg-gray-50 dark:bg-neutral-700/30 rounded-xl p-4 border-2 border-transparent hover:border-orange-200 dark:hover:border-orange-800/50 transition-all">
      <div className="flex items-start justify-between">
        <div className="flex-1">
          {/* Server info */}
          <div className="flex items-center gap-3 mb-2">
            <div className="w-8 h-8 rounded-lg bg-gradient-to-br from-orange-100 to-orange-50 dark:from-orange-900/40 dark:to-orange-800/20 flex items-center justify-center">
              <Package className="w-4 h-4 text-orange-600 dark:text-orange-400" />
            </div>
            <div>
              <h3 className="font-semibold text-gray-900 dark:text-white">{server.id}</h3>
              <p className="text-xs text-gray-500 dark:text-neutral-400">{server.description}</p>
            </div>
          </div>

          {/* Status and tools */}
          <div className="flex items-center gap-4 ml-11">
            <div className="flex items-center gap-1.5">
              <Circle className={`w-2 h-2 fill-current ${getStatusColor()}`} />
              <span className={`text-xs font-medium ${getStatusColor()}`}>
                {getStatusText()}
              </span>
            </div>
            <div className="flex items-center gap-1.5 text-xs text-gray-500 dark:text-neutral-400">
              <Zap className="w-3 h-3" />
              <span>{server.tool_count} tools</span>
            </div>
          </div>
        </div>

        {/* Toggle switch */}
        <button
          onClick={() => onToggle(server.id, server.enabled)}
          disabled={isToggling}
          className={`relative inline-flex h-6 w-11 items-center rounded-full transition-colors focus:outline-none focus:ring-2 focus:ring-orange-500 focus:ring-offset-2 dark:focus:ring-offset-neutral-800 ${
            server.enabled
              ? 'bg-orange-500'
              : 'bg-gray-300 dark:bg-neutral-600'
          } ${isToggling ? 'opacity-50 cursor-not-allowed' : ''}`}
        >
          <span
            className={`inline-block h-4 w-4 transform rounded-full bg-white shadow-lg transition-transform ${
              server.enabled ? 'translate-x-6' : 'translate-x-1'
            }`}
          />
        </button>
      </div>
    </div>
  );
};

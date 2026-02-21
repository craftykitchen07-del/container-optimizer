/**
 * @license
 * SPDX-License-Identifier: Apache-2.0
 */

import React, { useState, useRef, useMemo } from 'react';
import { 
  Box, 
  Upload, 
  Download, 
  Settings, 
  BarChart3, 
  AlertCircle, 
  CheckCircle2,
  Trash2,
  Maximize2,
  Weight,
  Layers
} from 'lucide-react';
import { motion, AnimatePresence } from 'motion/react';
import Papa from 'papaparse';
import * as XLSX from 'xlsx';
import Plot from 'react-plotly.js';
import { Packer, Bin, Item, PackedItem } from './lib/binpacking';

// Types for CSV data
interface CSVRow {
  Item_Code: string;
  Carton_Count: string;
  L: string;
  W: string;
  H: string;
  Weight: string;
}

export default function App() {
  // Container State
  const [binConfig, setBinConfig] = useState<Bin>({
    width: 235, // Standard 20ft container internal width (cm)
    height: 239, // Standard 20ft container internal height (cm)
    depth: 590,  // Standard 20ft container internal length (cm)
    maxWeight: 28000 // Standard 20ft container max payload (kg)
  });

  // Items State
  const [items, setItems] = useState<Item[]>([]);
  const [results, setResults] = useState<{
    packed: PackedItem[];
    unpacked: Item[];
    totalWeight: number;
    efficiency: number;
  } | null>(null);

  const [isPacking, setIsPacking] = useState(false);
  const fileInputRef = useRef<HTMLInputElement>(null);

  // Handle CSV Upload
  const handleFileUpload = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;

    Papa.parse<CSVRow>(file, {
      header: true,
      skipEmptyLines: true,
      complete: (results) => {
        const parsedItems: Item[] = [];
        results.data.forEach((row) => {
          const count = parseInt(row.Carton_Count) || 1;
          for (let i = 0; i < count; i++) {
            parsedItems.push({
              id: `${row.Item_Code}-${i}`,
              name: row.Item_Code,
              width: parseFloat(row.W),
              height: parseFloat(row.H),
              depth: parseFloat(row.L),
              weight: parseFloat(row.Weight),
              allowedRotations: [0, 1, 2, 3, 4, 5]
            });
          }
        });
        setItems(parsedItems);
      },
      error: (error) => {
        console.error('CSV Parsing Error:', error);
        alert('Error parsing CSV file. Please ensure it follows the required format.');
      }
    });
  };

  // Run Packing Optimization
  const runOptimization = () => {
    if (items.length === 0) return;
    setIsPacking(true);
    
    // Use setTimeout to allow UI to update before heavy computation
    setTimeout(() => {
      const packer = new Packer(binConfig);
      items.forEach(item => packer.addItem(item));
      const outcome = packer.pack();
      setResults(outcome);
      setIsPacking(false);
    }, 100);
  };

  // Export to Excel
  const exportToExcel = () => {
    if (!results) return;

    const exportData = results.packed.map((item, index) => ({
      'Sequence': index + 1,
      'Item Code': item.name,
      'X (cm)': item.x,
      'Y (cm)': item.y,
      'Z (cm)': item.z,
      'Width (cm)': item.actualWidth,
      'Height (cm)': item.actualHeight,
      'Depth (cm)': item.actualDepth,
      'Weight (kg)': item.weight,
      'Rotation': item.rotation
    }));

    const ws = XLSX.utils.json_to_sheet(exportData);
    const wb = XLSX.utils.book_new();
    XLSX.utils.book_append_sheet(wb, ws, 'Loading Sequence');
    XLSX.writeFile(wb, 'Container_Loading_Sequence.xlsx');
  };

  // 3D Visualization Data
  const plotData = useMemo(() => {
    if (!results) return [];

    const traces: any[] = [];

    // Container Outline
    traces.push({
      type: 'mesh3d',
      x: [0, binConfig.width, binConfig.width, 0, 0, binConfig.width, binConfig.width, 0],
      y: [0, 0, binConfig.height, binConfig.height, 0, 0, binConfig.height, binConfig.height],
      z: [0, 0, 0, 0, binConfig.depth, binConfig.depth, binConfig.depth, binConfig.depth],
      i: [7, 0, 0, 0, 4, 4, 6, 6, 4, 0, 3, 2],
      j: [3, 4, 1, 2, 5, 6, 5, 2, 0, 1, 6, 3],
      k: [0, 7, 2, 3, 6, 7, 1, 1, 5, 5, 7, 6],
      opacity: 0.1,
      color: '#141414',
      name: 'Container'
    });

    // Packed Items
    results.packed.forEach((item, idx) => {
      const x = [item.x, item.x + item.actualWidth];
      const y = [item.y, item.y + item.actualHeight];
      const z = [item.z, item.z + item.actualDepth];

      // Create a box mesh for each item
      traces.push({
        type: 'mesh3d',
        x: [x[0], x[1], x[1], x[0], x[0], x[1], x[1], x[0]],
        y: [y[0], y[0], y[1], y[1], y[0], y[0], y[1], y[1]],
        z: [z[0], z[0], z[0], z[0], z[1], z[1], z[1], z[1]],
        i: [7, 0, 0, 0, 4, 4, 6, 6, 4, 0, 3, 2],
        j: [3, 4, 1, 2, 5, 6, 5, 2, 0, 1, 6, 3],
        k: [0, 7, 2, 3, 6, 7, 1, 1, 5, 5, 7, 6],
        opacity: 0.8,
        flatshading: true,
        color: `hsl(${(idx * 137.5) % 360}, 70%, 50%)`,
        name: item.name,
        hoverinfo: 'name+text',
        text: `Pos: (${item.x}, ${item.y}, ${item.z})<br>Dim: ${item.actualWidth}x${item.actualHeight}x${item.actualDepth}`
      });
    });

    return traces;
  }, [results, binConfig]);

  return (
    <div className="min-h-screen bg-[#E4E3E0] text-[#141414] font-sans selection:bg-[#141414] selection:text-[#E4E3E0]">
      {/* Header */}
      <header className="border-b border-[#141414] p-6 flex flex-col md:flex-row justify-between items-start md:items-center gap-4">
        <div>
          <h1 className="text-3xl font-serif italic tracking-tight flex items-center gap-3">
            <Box className="w-8 h-8" />
            PackMaster 3D
          </h1>
          <p className="text-xs uppercase tracking-widest opacity-50 font-mono mt-1">Container Optimization Engine v1.0</p>
        </div>
        
        <div className="flex items-center gap-3">
          <button 
            onClick={() => fileInputRef.current?.click()}
            className="flex items-center gap-2 px-4 py-2 border border-[#141414] hover:bg-[#141414] hover:text-[#E4E3E0] transition-colors text-sm font-medium"
          >
            <Upload className="w-4 h-4" />
            Upload CSV
          </button>
          <input 
            type="file" 
            ref={fileInputRef} 
            onChange={handleFileUpload} 
            accept=".csv" 
            className="hidden" 
          />
          
          <button 
            onClick={runOptimization}
            disabled={items.length === 0 || isPacking}
            className="flex items-center gap-2 px-4 py-2 bg-[#141414] text-[#E4E3E0] hover:opacity-90 transition-opacity text-sm font-medium disabled:opacity-30"
          >
            {isPacking ? 'Optimizing...' : 'Run Optimizer'}
          </button>
        </div>
      </header>

      <main className="grid grid-cols-1 lg:grid-cols-12 min-h-[calc(100vh-100px)]">
        {/* Sidebar Controls */}
        <aside className="lg:col-span-3 border-r border-[#141414] p-6 space-y-8">
          <section>
            <h2 className="text-xs font-mono uppercase tracking-widest opacity-50 mb-4 flex items-center gap-2">
              <Settings className="w-3 h-3" />
              Container Config
            </h2>
            <div className="space-y-4">
              <div className="grid grid-cols-2 gap-4">
                <div className="space-y-1">
                  <label className="text-[10px] uppercase font-bold opacity-70">Width (cm)</label>
                  <input 
                    type="number" 
                    value={binConfig.width}
                    onChange={(e) => setBinConfig({...binConfig, width: parseFloat(e.target.value)})}
                    className="w-full bg-transparent border-b border-[#141414]/20 focus:border-[#141414] outline-none py-1 font-mono text-sm"
                  />
                </div>
                <div className="space-y-1">
                  <label className="text-[10px] uppercase font-bold opacity-70">Height (cm)</label>
                  <input 
                    type="number" 
                    value={binConfig.height}
                    onChange={(e) => setBinConfig({...binConfig, height: parseFloat(e.target.value)})}
                    className="w-full bg-transparent border-b border-[#141414]/20 focus:border-[#141414] outline-none py-1 font-mono text-sm"
                  />
                </div>
              </div>
              <div className="grid grid-cols-2 gap-4">
                <div className="space-y-1">
                  <label className="text-[10px] uppercase font-bold opacity-70">Depth (cm)</label>
                  <input 
                    type="number" 
                    value={binConfig.depth}
                    onChange={(e) => setBinConfig({...binConfig, depth: parseFloat(e.target.value)})}
                    className="w-full bg-transparent border-b border-[#141414]/20 focus:border-[#141414] outline-none py-1 font-mono text-sm"
                  />
                </div>
                <div className="space-y-1">
                  <label className="text-[10px] uppercase font-bold opacity-70">Max Wt (kg)</label>
                  <input 
                    type="number" 
                    value={binConfig.maxWeight}
                    onChange={(e) => setBinConfig({...binConfig, maxWeight: parseFloat(e.target.value)})}
                    className="w-full bg-transparent border-b border-[#141414]/20 focus:border-[#141414] outline-none py-1 font-mono text-sm"
                  />
                </div>
              </div>
            </div>
          </section>

          <section>
            <h2 className="text-xs font-mono uppercase tracking-widest opacity-50 mb-4 flex items-center gap-2">
              <BarChart3 className="w-3 h-3" />
              Current Queue
            </h2>
            <div className="bg-[#141414]/5 p-4 rounded-sm border border-[#141414]/10">
              <div className="flex justify-between items-center mb-2">
                <span className="text-xs font-medium">Total Items</span>
                <span className="font-mono text-sm">{items.length}</span>
              </div>
              <div className="flex justify-between items-center">
                <span className="text-xs font-medium">Total Volume</span>
                <span className="font-mono text-sm">
                  {(items.reduce((acc, i) => acc + (i.width * i.height * i.depth), 0) / 1000000).toFixed(2)} m³
                </span>
              </div>
              {items.length > 0 && (
                <button 
                  onClick={() => {setItems([]); setResults(null);}}
                  className="mt-4 w-full py-2 text-[10px] uppercase font-bold border border-[#141414]/20 hover:bg-red-500 hover:text-white hover:border-red-500 transition-all flex items-center justify-center gap-2"
                >
                  <Trash2 className="w-3 h-3" />
                  Clear Queue
                </button>
              )}
            </div>
          </section>

          {results && (
            <motion.section 
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              className="space-y-4"
            >
              <h2 className="text-xs font-mono uppercase tracking-widest opacity-50 mb-4 flex items-center gap-2">
                <CheckCircle2 className="w-3 h-3" />
                Optimization Results
              </h2>
              <div className="grid grid-cols-2 gap-4">
                <div className="bg-[#141414] text-[#E4E3E0] p-3 rounded-sm">
                  <p className="text-[9px] uppercase opacity-60 mb-1">Efficiency</p>
                  <p className="text-xl font-mono">{results.efficiency.toFixed(1)}%</p>
                </div>
                <div className="bg-[#141414] text-[#E4E3E0] p-3 rounded-sm">
                  <p className="text-[9px] uppercase opacity-60 mb-1">Packed</p>
                  <p className="text-xl font-mono">{results.packed.length}/{items.length}</p>
                </div>
              </div>
              <div className="bg-[#141414] text-[#E4E3E0] p-3 rounded-sm">
                <p className="text-[9px] uppercase opacity-60 mb-1">Total Weight</p>
                <p className="text-xl font-mono">{results.totalWeight.toLocaleString()} kg</p>
                <div className="mt-2 h-1 bg-[#E4E3E0]/20 rounded-full overflow-hidden">
                  <div 
                    className="h-full bg-emerald-400" 
                    style={{ width: `${Math.min(100, (results.totalWeight / binConfig.maxWeight) * 100)}%` }}
                  />
                </div>
              </div>
              
              <button 
                onClick={exportToExcel}
                className="w-full py-3 bg-emerald-600 text-white font-bold text-xs uppercase tracking-widest flex items-center justify-center gap-2 hover:bg-emerald-700 transition-colors"
              >
                <Download className="w-4 h-4" />
                Export Sequence
              </button>
            </motion.section>
          )}
        </aside>

        {/* Visualization Area */}
        <div className="lg:col-span-9 flex flex-col">
          <div className="flex-1 relative bg-[#DCDAD7] min-h-[500px]">
            {items.length === 0 ? (
              <div className="absolute inset-0 flex flex-col items-center justify-center p-12 text-center opacity-30">
                <Box className="w-24 h-24 mb-6" />
                <h3 className="text-2xl font-serif italic">No Data Loaded</h3>
                <p className="max-w-xs text-sm mt-2">Upload a CSV file containing your item dimensions and weights to begin optimization.</p>
              </div>
            ) : (
              <div className="w-full h-full">
                <Plot
                  data={plotData}
                  layout={{
                    autosize: true,
                    paper_bgcolor: 'rgba(0,0,0,0)',
                    plot_bgcolor: 'rgba(0,0,0,0)',
                    margin: { l: 0, r: 0, b: 0, t: 0 },
                    scene: {
                      aspectmode: 'data',
                      xaxis: { title: 'Width', showgrid: true, zeroline: true },
                      yaxis: { title: 'Height', showgrid: true, zeroline: true },
                      zaxis: { title: 'Depth', showgrid: true, zeroline: true },
                      camera: {
                        eye: { x: 1.5, y: 1.5, z: 1.5 }
                      }
                    },
                    showlegend: false,
                  }}
                  useResizeHandler={true}
                  style={{ width: '100%', height: '100%' }}
                  config={{ displayModeBar: true, responsive: true }}
                />
              </div>
            )}
            
            {/* Overlay Stats */}
            {results && (
              <div className="absolute bottom-6 left-6 flex gap-4">
                <div className="bg-white/80 backdrop-blur-md border border-[#141414]/10 p-3 rounded-sm shadow-sm flex items-center gap-3">
                  <div className="p-2 bg-[#141414] text-[#E4E3E0] rounded-sm">
                    <Maximize2 className="w-4 h-4" />
                  </div>
                  <div>
                    <p className="text-[9px] uppercase font-bold opacity-50">Volume Used</p>
                    <p className="text-sm font-mono">
                      {(results.packed.reduce((acc, i) => acc + (i.actualWidth * i.actualHeight * i.actualDepth), 0) / 1000000).toFixed(2)} m³
                    </p>
                  </div>
                </div>
                <div className="bg-white/80 backdrop-blur-md border border-[#141414]/10 p-3 rounded-sm shadow-sm flex items-center gap-3">
                  <div className="p-2 bg-[#141414] text-[#E4E3E0] rounded-sm">
                    <Weight className="w-4 h-4" />
                  </div>
                  <div>
                    <p className="text-[9px] uppercase font-bold opacity-50">Weight Load</p>
                    <p className="text-sm font-mono">{results.totalWeight} kg</p>
                  </div>
                </div>
              </div>
            )}
          </div>

          {/* Data Table / Log */}
          <div className="h-64 border-t border-[#141414] bg-white overflow-auto">
            <table className="w-full text-left border-collapse">
              <thead className="sticky top-0 bg-white border-b border-[#141414] z-10">
                <tr>
                  <th className="p-3 text-[10px] uppercase font-mono opacity-50">Seq</th>
                  <th className="p-3 text-[10px] uppercase font-mono opacity-50">Item Code</th>
                  <th className="p-3 text-[10px] uppercase font-mono opacity-50">Dimensions (WxHxD)</th>
                  <th className="p-3 text-[10px] uppercase font-mono opacity-50">Position (X,Y,Z)</th>
                  <th className="p-3 text-[10px] uppercase font-mono opacity-50">Weight</th>
                  <th className="p-3 text-[10px] uppercase font-mono opacity-50">Status</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#141414]/5">
                {results ? (
                  <>
                    {results.packed.map((item, idx) => (
                      <tr key={item.id} className="hover:bg-[#141414]/5 transition-colors">
                        <td className="p-3 font-mono text-xs">{idx + 1}</td>
                        <td className="p-3 font-medium text-xs">{item.name}</td>
                        <td className="p-3 font-mono text-xs">{item.actualWidth}x{item.actualHeight}x{item.actualDepth}</td>
                        <td className="p-3 font-mono text-xs">({item.x}, {item.y}, {item.z})</td>
                        <td className="p-3 font-mono text-xs">{item.weight} kg</td>
                        <td className="p-3">
                          <span className="px-2 py-0.5 bg-emerald-100 text-emerald-700 rounded-full text-[9px] font-bold uppercase">Packed</span>
                        </td>
                      </tr>
                    ))}
                    {results.unpacked.map((item) => (
                      <tr key={item.id} className="bg-red-50/50 hover:bg-red-50 transition-colors">
                        <td className="p-3 font-mono text-xs">-</td>
                        <td className="p-3 font-medium text-xs">{item.name}</td>
                        <td className="p-3 font-mono text-xs">{item.width}x{item.height}x{item.depth}</td>
                        <td className="p-3 font-mono text-xs">-</td>
                        <td className="p-3 font-mono text-xs">{item.weight} kg</td>
                        <td className="p-3">
                          <span className="px-2 py-0.5 bg-red-100 text-red-700 rounded-full text-[9px] font-bold uppercase">No Fit</span>
                        </td>
                      </tr>
                    ))}
                  </>
                ) : (
                  items.map((item, idx) => (
                    <tr key={item.id} className="opacity-50">
                      <td className="p-3 font-mono text-xs">{idx + 1}</td>
                      <td className="p-3 font-medium text-xs">{item.name}</td>
                      <td className="p-3 font-mono text-xs">{item.width}x{item.height}x{item.depth}</td>
                      <td className="p-3 font-mono text-xs">-</td>
                      <td className="p-3 font-mono text-xs">{item.weight} kg</td>
                      <td className="p-3">
                        <span className="px-2 py-0.5 bg-gray-100 text-gray-500 rounded-full text-[9px] font-bold uppercase">Pending</span>
                      </td>
                    </tr>
                  ))
                )}
              </tbody>
            </table>
          </div>
        </div>
      </main>

      {/* Footer / Status Bar */}
      <footer className="border-t border-[#141414] p-3 bg-[#141414] text-[#E4E3E0] flex justify-between items-center text-[10px] font-mono uppercase tracking-widest">
        <div className="flex gap-6">
          <span>System: Active</span>
          <span>Engine: Heuristic 3D-FFD</span>
        </div>
        <div>
          {items.length > 0 ? `${items.length} Items in Queue` : 'Ready for input'}
        </div>
      </footer>
    </div>
  );
}

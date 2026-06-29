import React, { useState, useEffect } from 'react';

export default function App() {
  const [datos, setDatos] = useState({
    gcode_state: "DESCONOCIDO",
    mc_percent: 0,
    nozzle_temper: 0,
    bed_temper: 0,
    subtask_name: "Cargando..."
  });
  const [conectado, setConectado] = useState(false);

  useEffect(() => {
    const ws = new WebSocket("ws://localhost:8000/ws");

    ws.onopen = () => setConectado(true);
    ws.onclose = () => setConectado(false);
    
    ws.onmessage = (event) => {
      const nuevaData = JSON.parse(event.data);
      setDatos(nuevaData);
    };

    return () => ws.close();
  }, []);

  return (
    <div style={{ padding: '20px', fontFamily: 'sans-serif', maxWidth: '500px', margin: 'auto' }}>
      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
        <h2>Panel Bambu Lab</h2>
        <span style={{
          padding: '5px 10px', borderRadius: '15px', fontSize: '12px',
          backgroundColor: conectado ? '#d4edda' : '#f8d7da', color: conectado ? '#155724' : '#721c24'
        }}>
          {conectado ? '● Servidor Online' : '○ Desconectado'}
        </span>
      </div>

      <div style={{ border: '1px solid #ccc', borderRadius: '8px', padding: '15px', backgroundColor: '#f9f9f9', color: '#333' }}>
        <p><strong>Archivo:</strong> {datos.subtask_name}</p>
        <p><strong>Estado G-code:</strong> <span style={{ color: '#007bff', fontWeight: 'bold' }}>{datos.gcode_state}</span></p>
        
        <div style={{ marginTop: '10px', marginBottom: '5px' }}><strong>Progreso: {datos.mc_percent}%</strong></div>
        <div style={{ width: '100%', backgroundColor: '#e9ecef', borderRadius: '4px', height: '15px', overflow: 'hidden' }}>
          <div style={{ width: `${datos.mc_percent}%`, backgroundColor: '#28a745', height: '100%', transition: 'width 0.5s' }}></div>
        </div>

        <div style={{ display: 'flex', justifyContent: 'space-between', marginTop: '20px', borderTop: '1px solid #eee', paddingTop: '10px' }}>
          <div>
            <span style={{ fontSize: '12px', color: '#666' }}>Temp. Boquilla</span>
            <div style={{ fontSize: '20px', fontWeight: 'bold' }}>{Number(datos.nozzle_temper).toFixed(1)}°C</div>
          </div>
          <div>
            <span style={{ fontSize: '12px', color: '#666' }}>Temp. Cama</span>
            <div style={{ fontSize: '20px', fontWeight: 'bold' }}>{Number(datos.bed_temper).toFixed(1)}°C</div>
          </div>
        </div>
      </div>
    </div>
  );
}

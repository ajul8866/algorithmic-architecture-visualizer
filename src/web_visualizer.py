import os
import json
import uuid
import threading
from flask import Flask, render_template, request, jsonify
from .ast_parser import ASTParser
from .instrumentation import ExecutionTracer
from .renderers import CytoscapeRenderer
from .data_models import ExecutionTrace, ArchitectureGraph, ProjectMetadata
from .performance_tracker import PerformanceTracker
from .logger import get_logger
from .config import Config

logger = get_logger(__name__)

class WebVisualizer:
    def __init__(self, config=None):
        self.config = config or Config()
        self.app = Flask(
            __name__,
            template_folder=os.path.join(os.path.dirname(__file__), 'templates'),
            static_folder=None
        )
        self.app.config['SECRET_KEY'] = str(uuid.uuid4())
        
        self.parser = ASTParser()
        self.tracer = ExecutionTracer()
        self.renderer = CytoscapeRenderer()
        self.perf_tracker = PerformanceTracker()
        
        self.execution_data = {}
        self.project_metadata = ProjectMetadata()
        
        self.routes()
        
    def routes(self):
        @self.app.route('/')
        def index():
            return render_template('index.html')
            
        @self.app.route('/visualize')
        def visualize():
            return render_template('visualize.html')
            
        @self.app.route('/api/parse', methods=['POST'])
        def parse_code():
            try:
                data = request.get_json()
                if not data or 'code' not in data:
                    return jsonify({'error': 'No code provided'}), 400
                    
                code = data['code']
                self.project_metadata.code = code
                
                # Parse AST and build architecture graph
                tree = self.parser.parse(code)
                graph = self.parser.build_architecture_graph(tree)
                
                # Render the graph for web display
                graph_data = self.renderer.render_graph(graph)
                
                return jsonify({
                    'success': True,
                    'graph': graph_data,
                    'metadata': {
                        'node_count': graph_data.get('node_count', 0),
                        'edge_count': graph_data.get('edge_count', 0),
                        'code_length': len(code)
                    }
                })
                
            except Exception as e:
                logger.error(f"Error parsing code: {str(e)}")
                return jsonify({'error': f'Error parsing code: {str(e)}'}), 500
                
        @self.app.route('/api/execute', methods=['POST'])
        def execute_code():
            try:
                data = request.get_json()
                if not data or 'code' not in data:
                    return jsonify({'error': 'No code provided'}), 400
                    
                code = data['code']
                
                # Start performance tracking
                self.perf_tracker.start_monitoring()
                
                # Execute the code with tracing
                trace = self.tracer.execute_and_trace(code)
                
                # Get performance data
                perf_data = self.perf_tracker.get_current_metrics()
                
                # Render execution trace
                trace_data = self.renderer.render_trace(trace)
                
                # Store execution data for animation
                exec_id = str(uuid.uuid4())
                self.execution_data[exec_id] = {
                    'trace': trace_data,
                    'performance': perf_data
                }
                
                return jsonify({
                    'success': True,
                    'execution_id': exec_id,
                    'trace': trace_data,
                    'performance': perf_data
                })
                
            except Exception as e:
                logger.error(f"Error executing code: {str(e)}")
                return jsonify({'error': f'Error executing code: {str(e)}'}), 500
                
        @self.app.route('/api/animation/<exec_id>')
        def get_animation_data(exec_id):
            if exec_id not in self.execution_data:
                return jsonify({'error': 'Execution not found'}), 404
                
            try:
                # Return animation-ready data
                data = self.execution_data[exec_id]
                return jsonify({
                    'success': True,
                    'frames': self.renderer.create_animation_frames(data['trace']),
                    'performance': data['performance']
                })
                
            except Exception as e:
                logger.error(f"Error getting animation data: {str(e)}")
                return jsonify({'error': f'Error getting animation data: {str(e)}'}), 500
                
    def run(self, host='127.0.0.1', port=5000, debug=False):
        self.app.run(host=host, port=port, debug=debug, threaded=True)

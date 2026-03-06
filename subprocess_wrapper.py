#!/usr/bin/env python3
"""
Subprocess Wrapper with Error Handling
Provides robust subprocess execution with retries and error handling
"""

import subprocess
import sys
import time
from typing import Dict, Any, Optional, List


class SubprocessRunner:
    """Runs subprocess commands with error handling and retries."""
    
    def __init__(self, timeout: int = 60, max_retries: int = 2, retry_delay: float = 1.0):
        self.timeout = timeout
        self.max_retries = max_retries
        self.retry_delay = retry_delay
    
    def run(self, cmd: List[str], capture_output: bool = True, 
            text: bool = True, check: bool = False) -> Dict[str, Any]:
        """
        Run command with error handling and retries.
        
        Returns:
            Dict with: success, returncode, stdout, stderr, error, retries
        """
        result = {
            'success': False,
            'returncode': -1,
            'stdout': '',
            'stderr': '',
            'error': None,
            'retries': 0
        }
        
        for attempt in range(self.max_retries + 1):
            try:
                proc_result = subprocess.run(
                    cmd,
                    capture_output=capture_output,
                    text=text,
                    timeout=self.timeout
                )
                
                result['returncode'] = proc_result.returncode
                result['stdout'] = proc_result.stdout
                result['stderr'] = proc_result.stderr
                result['retries'] = attempt
                
                # Check if successful
                if proc_result.returncode == 0:
                    result['success'] = True
                    return result
                elif check:
                    result['error'] = f"Command failed with code {proc_result.returncode}"
                    
            except subprocess.TimeoutExpired as e:
                result['error'] = f"Timeout after {self.timeout}s"
                result['stderr'] = str(e)
            except FileNotFoundError as e:
                result['error'] = f"Command not found: {cmd[0]}"
                result['stderr'] = str(e)
                return result  # Don't retry for missing commands
            except Exception as e:
                result['error'] = f"Unexpected error: {str(e)}"
                result['stderr'] = str(e)
            
            # Retry if not last attempt
            if attempt < self.max_retries:
                time.sleep(self.retry_delay)
                print(f"  ⚠️  Retry {attempt + 1}/{self.max_retries} for {' '.join(cmd[:3])}...")
        
        return result


def run_command(cmd: List[str], timeout: int = 60, 
                max_retries: int = 2) -> Dict[str, Any]:
    """Convenience function to run command with error handling."""
    runner = SubprocessRunner(timeout=timeout, max_retries=max_retries)
    return runner.run(cmd)


def run_python_script(script: str, args: List[str] = None, 
                      timeout: int = 60) -> Dict[str, Any]:
    """Run Python script with error handling."""
    cmd = [sys.executable, script]
    if args:
        cmd.extend(args)
    return run_command(cmd, timeout=timeout)

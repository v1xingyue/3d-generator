#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Complete workflow script for image to 3D STL generation
Combines image generation and 3D model creation with job polling and result download
"""

import json
import os
import time
import base64
import re
import zipfile
import requests
import argparse
import uuid
import mimetypes
from typing import Optional, Dict, Any
from openai import OpenAI
from tencentcloud.common.common_client import CommonClient
from tencentcloud.common import credential
from tencentcloud.common.exception.tencent_cloud_sdk_exception import TencentCloudSDKException
from tencentcloud.common.profile.client_profile import ClientProfile
from tencentcloud.common.profile.http_profile import HttpProfile
from config import get_config_value
from prompt import get_prompt_for_style


def file_to_base64_with_mime(file_path):
    """
    Convert file to base64 data URL with MIME type.
    Returns a data URL string for the given file.
    """
    mime_type, _ = mimetypes.guess_type(file_path)
    if mime_type is None:
        mime_type = "application/octet-stream"
    with open(file_path, "rb") as file:
        encoded = base64.b64encode(file.read()).decode("utf-8")
    return f"data:{mime_type};base64,{encoded}"


class ImageTo3DWorkflow:
    """Complete workflow for converting image to 3D STL model"""
    
    def __init__(self, base_output_dir: str = "test_output", original_image_path: str = None):
        """Initialize the workflow with required clients"""
        self.base_output_dir = base_output_dir
        self.original_image_path = original_image_path
        # Create unique session directory with timestamp
        timestamp = time.strftime("%Y%m%d_%H%M%S")
        self.session_id = str(uuid.uuid4())[:8]
        self.session_dir = os.path.join(base_output_dir, f"session_{timestamp}_{self.session_id}")
        os.makedirs(self.session_dir, exist_ok=True)
        print(f"📁 Created session directory: {self.session_dir}")
        
        # Copy original image to session directory
        if original_image_path and os.path.exists(original_image_path):
            import shutil
            original_filename = os.path.basename(original_image_path)
            self.original_image_session_path = os.path.join(self.session_dir, f"original_{original_filename}")
            shutil.copy2(original_image_path, self.original_image_session_path)
            print(f"📁 Copied original image to: {self.original_image_session_path}")
        # Initialize OpenAI client for image generation
        self.openai_client = OpenAI(
            base_url=get_config_value('api.openrouter.base_url', 'https://openrouter.ai/api/v1'),
            api_key=get_config_value('api.openrouter.api_key'),
        )
        
        # Initialize Tencent Cloud client for 3D generation
        self.cred = credential.Credential(
            get_config_value('api.tencentcloud.secret_id'), 
            get_config_value('api.tencentcloud.secret_key')
        )
        
        httpProfile = HttpProfile()
        httpProfile.endpoint = get_config_value('api.tencentcloud.endpoint', 'ai3d.tencentcloudapi.com')
        clientProfile = ClientProfile()
        clientProfile.httpProfile = httpProfile
        
        self.tencent_client = CommonClient(
            "ai3d", 
            get_config_value('api.tencentcloud.version', '2025-05-13'), 
            self.cred, 
            get_config_value('api.tencentcloud.region', 'ap-guangzhou'), 
            profile=clientProfile
        )
    
    def generate_styled_image(self, image_path: str, style: str = "q_style") -> str:
        """
        Generate a styled image using OpenAI API
        
        Args:
            image_path: Path to the input image
            style: Style decoration (q_style or realistic)
            
        Returns:
            Base64 encoded image data
        """
        print(f"Generating styled image from {image_path} with style: {style}")
        
        # Get prompt from prompt.py
        prompt = get_prompt_for_style(style)
        
        # Convert image to base64
        image_url = file_to_base64_with_mime(image_path)
        
        print("Requesting image generation...")
        
        # Generate image using OpenAI API
        completion = self.openai_client.chat.completions.create(
            extra_body={},
            model=get_config_value('api.openrouter.model', 'google/gemini-2.5-flash-image-preview'),
            messages=[
                {
                    "role": "user",
                    "content": [
                        {
                            "type": "text",
                            "text": prompt
                        },
                        {
                            "type": "image_url",
                            "image_url": {
                                "url": image_url
                            }
                        }
                    ]
                }
            ]
        )
        
        print("Image generation completed")
        
        # Extract base64 image data from response
        response_dict = self._extract_response_dict(completion)
        base64_images = self._extract_base64_images(response_dict)
        
        if not base64_images:
            raise Exception("No image data found in response")
        
        # Save the generated image to session directory
        generated_image_path = os.path.join(self.session_dir, f"generated_image_{int(time.time())}.png")
        self._save_base64_image(base64_images[0], generated_image_path)
        print(f"💾 Generated image saved to: {generated_image_path}")
        
        return base64_images[0]
    
    def submit_3d_job(self, image_base64: str) -> str:
        """
        Submit 3D generation job using the generated image
        
        Args:
            image_base64: Base64 encoded image data
            
        Returns:
            Job ID
        """
        print("Submitting 3D generation job...")
        
        params = {
            "ImageBase64": image_base64,
            "ResultFormat": "STL"
        }
        
        try:
            response = self.tencent_client.call_json("SubmitHunyuanTo3DJob", params)
            job_id = response.get("Response", {}).get("JobId")
            
            if not job_id:
                raise Exception(f"Failed to get job ID from response: {response}")
            
            print(f"Job submitted successfully. Job ID: {job_id}")
            return job_id
            
        except TencentCloudSDKException as err:
            print(f"Failed to submit job: {err}")
            raise
    
    def poll_job_status(self, job_id: str, max_wait_time: int = 600, check_interval: int = 10) -> Dict[str, Any]:
        """
        Poll job status until completion
        
        Args:
            job_id: Job ID to poll
            max_wait_time: Maximum wait time in seconds
            check_interval: Check interval in seconds
            
        Returns:
            Final job status information
        """
        print(f"Polling job status for job ID: {job_id}")
        print(f"Will check every {check_interval} seconds for up to {max_wait_time} seconds")
        
        start_time = time.time()
        check_count = 0
        
        while time.time() - start_time < max_wait_time:
            try:
                check_count += 1
                elapsed_time = int(time.time() - start_time)
                
                print(f"\n--- Check #{check_count} (elapsed: {elapsed_time}s) ---")
                
                params = {"JobId": job_id}
                response = self.tencent_client.call_json("QueryHunyuanTo3DJob", params)
                
                job_info = response.get("Response", {})
                status = job_info.get("Status")
                progress = job_info.get("Progress", 0)
                create_time = job_info.get("CreateTime", "Unknown")
                update_time = job_info.get("UpdateTime", "Unknown")
                
                print(f"Status: {status}")
                print(f"Progress: {progress}%")
                print(f"Created: {create_time}")
                print(f"Updated: {update_time}")
                
                if status == "SUCCESS" or status == "DONE":
                    print("🎉 Job completed successfully!")
                    
                    # Check for ResultFile3Ds array (new format)
                    result_files = job_info.get("ResultFile3Ds", [])
                    if result_files:
                        print(f"Found {len(result_files)} result files:")
                        for i, file_info in enumerate(result_files):
                            file_type = file_info.get("Type", "Unknown")
                            file_url = file_info.get("Url", "")
                            preview_url = file_info.get("PreviewImageUrl", "")
                            print(f"  File {i+1}: {file_type} - {file_url}")
                            if preview_url:
                                print(f"    Preview: {preview_url}")
                    else:
                        # Fallback to old format
                        result_url = job_info.get("ResultUrl", "")
                        if result_url:
                            print(f"Result URL: {result_url}")
                    
                    return job_info
                elif status == "FAILED" or status == "FAIL":
                    error_msg = job_info.get("ErrorMessage", "Unknown error")
                    print(f"❌ Job failed: {error_msg}")
                    raise Exception(f"Job failed: {error_msg}")
                elif status == "PROCESSING" or status == "RUN":
                    print("⏳ Job is still processing...")
                else:
                    print(f"ℹ️  Job status: {status}")
                
                remaining_time = max_wait_time - elapsed_time
                print(f"Remaining time: {remaining_time}s")
                
                if remaining_time > 0:
                    print(f"Waiting {check_interval} seconds before next check...")
                    time.sleep(check_interval)
                
            except TencentCloudSDKException as err:
                print(f"❌ Error polling job status: {err}")
                print(f"Retrying in {check_interval} seconds...")
                time.sleep(check_interval)
        
        elapsed_total = int(time.time() - start_time)
        print(f"\n⏰ Job polling timed out after {elapsed_total} seconds")
        raise Exception(f"Job polling timed out after {max_wait_time} seconds")
    
    def download_and_extract_result(self, job_result: Dict[str, Any]) -> str:
        """
        Download result files from job result
        
        Args:
            job_result: Job result containing file information
            
        Returns:
            Path to directory containing downloaded files
        """
        print(f"\n📥 Downloading result files...")
        
        # Use session directory for output
        output_dir = self.session_dir
        print(f"📁 Using session directory: {output_dir}")
        
        # Check for ResultFile3Ds array (new format)
        result_files = job_result.get("ResultFile3Ds", [])
        if result_files:
            print(f"📋 Found {len(result_files)} result files to download")
            
            for i, file_info in enumerate(result_files, 1):
                file_type = file_info.get("Type", "Unknown")
                file_url = file_info.get("Url", "")
                preview_url = file_info.get("PreviewImageUrl", "")
                
                print(f"\n📄 Downloading file {i}/{len(result_files)}: {file_type}")
                print(f"🔗 URL: {file_url}")
                
                if preview_url:
                    print(f"🖼️  Preview: {preview_url}")
                
                # Download the file
                try:
                    print("⏳ Starting download...")
                    response = requests.get(file_url, stream=True)
                    response.raise_for_status()
                    
                    # Create filename based on type and index
                    file_extension = file_type.lower()
                    filename = f"model_{i}.{file_extension}"
                    file_path = os.path.join(output_dir, filename)
                    
                    total_size = int(response.headers.get('content-length', 0))
                    downloaded_size = 0
                    
                    with open(file_path, 'wb') as f:
                        for chunk in response.iter_content(chunk_size=8192):
                            if chunk:
                                f.write(chunk)
                                downloaded_size += len(chunk)
                                if total_size > 0:
                                    progress = (downloaded_size / total_size) * 100
                                    print(f"\r📥 Download progress: {progress:.1f}% ({downloaded_size}/{total_size} bytes)", end="", flush=True)
                    
                    print(f"\n✅ Download completed: {file_path}")
                    
                    # Download preview image if available
                    if preview_url:
                        preview_filename = f"preview_{i}.png"
                        preview_path = os.path.join(output_dir, preview_filename)
                        
                        print(f"🖼️  Downloading preview image...")
                        preview_response = requests.get(preview_url, stream=True)
                        preview_response.raise_for_status()
                        
                        with open(preview_path, 'wb') as f:
                            for chunk in preview_response.iter_content(chunk_size=8192):
                                if chunk:
                                    f.write(chunk)
                        
                        print(f"✅ Preview downloaded: {preview_path}")
                    
                except Exception as e:
                    print(f"❌ Error downloading file {i}: {e}")
                    continue
            
            # List all downloaded files
            downloaded_files = os.listdir(output_dir)
            print(f"\n📁 Downloaded files ({len(downloaded_files)}):")
            for file in downloaded_files:
                file_path = os.path.join(output_dir, file)
                if os.path.isfile(file_path):
                    size = os.path.getsize(file_path)
                    print(f"  📄 {file} ({size} bytes)")
            
            return output_dir
            
        else:
            # Fallback to old format (zip file)
            result_url = job_result.get("ResultUrl", "")
            if not result_url:
                raise Exception("No result files or URL found in job result")
            
            print(f"📥 Downloading zip file from: {result_url}")
            
            # Download the zip file
            zip_path = os.path.join(output_dir, "result.zip")
            print(f"💾 Downloading to: {zip_path}")
            
            try:
                print("⏳ Starting download...")
                response = requests.get(result_url, stream=True)
                response.raise_for_status()
                
                total_size = int(response.headers.get('content-length', 0))
                downloaded_size = 0
                
                with open(zip_path, 'wb') as f:
                    for chunk in response.iter_content(chunk_size=8192):
                        if chunk:
                            f.write(chunk)
                            downloaded_size += len(chunk)
                            if total_size > 0:
                                progress = (downloaded_size / total_size) * 100
                                print(f"\r📥 Download progress: {progress:.1f}% ({downloaded_size}/{total_size} bytes)", end="", flush=True)
                
                print(f"\n✅ Download completed: {zip_path}")
                
                # Extract the zip file
                print("📦 Extracting zip file...")
                extract_path = os.path.join(output_dir, "extracted")
                os.makedirs(extract_path, exist_ok=True)
                
                with zipfile.ZipFile(zip_path, 'r') as zip_ref:
                    file_list = zip_ref.namelist()
                    print(f"📋 Found {len(file_list)} files in zip")
                    
                    for i, filename in enumerate(file_list, 1):
                        print(f"📄 Extracting {i}/{len(file_list)}: {filename}")
                        zip_ref.extract(filename, extract_path)
                
                print(f"✅ Extraction completed: {extract_path}")
                
                # List extracted files
                extracted_files = os.listdir(extract_path)
                print(f"📁 Extracted files ({len(extracted_files)}):")
                for file in extracted_files:
                    file_path = os.path.join(extract_path, file)
                    if os.path.isfile(file_path):
                        size = os.path.getsize(file_path)
                        print(f"  📄 {file} ({size} bytes)")
                    else:
                        print(f"  📁 {file}/")
                
                return extract_path
                
            except Exception as e:
                print(f"❌ Error downloading or extracting result: {e}")
                raise
    
    def _extract_response_dict(self, completion) -> Dict[str, Any]:
        """Extract response dictionary from completion object"""
        if hasattr(completion, 'model_dump_json'):
            try:
                response_json = completion.model_dump_json(indent=2)
                return json.loads(response_json)
            except TypeError:
                # Fallback without ensure_ascii parameter
                response_json = completion.model_dump_json(indent=2)
                return json.loads(response_json)
        elif hasattr(completion, 'to_dict'):
            return completion.to_dict()
        elif hasattr(completion, '__dict__'):
            return completion.__dict__
        else:
            try:
                return json.loads(json.dumps(completion, ensure_ascii=False, indent=2))
            except Exception:
                return {}
    
    def _extract_base64_images(self, obj) -> list:
        """Recursively search for base64 image data in the response dict"""
        images = []
        if isinstance(obj, dict):
            for k, v in obj.items():
                if k in ("image", "image_url", "data", "content", "url"):
                    if isinstance(v, str) and v.startswith("data:image/"):
                        images.append(v)
                if isinstance(v, (dict, list)):
                    images.extend(self._extract_base64_images(v))
        elif isinstance(obj, list):
            for item in obj:
                images.extend(self._extract_base64_images(item))
        return images
    
    def _save_base64_image(self, data_url: str, filename: str):
        """Save base64 image data to file"""
        match = re.match(r"data:(image/[^;]+);base64,(.+)", data_url)
        if match:
            mime_type, b64data = match.groups()
            with open(filename, "wb") as imgf:
                imgf.write(base64.b64decode(b64data))
            print(f"Generated image saved to: {filename}")
    
    def run_complete_workflow(self, image_path: str, style: str = "q_style", 
                            max_wait_time: int = 600) -> str:
        """
        Run the complete workflow from image to 3D STL
        
        Args:
            image_path: Path to input image
            style: Style decoration (q_style or realistic)
            max_wait_time: Maximum wait time for job completion
            
        Returns:
            Path to session directory containing all files
        """
        print("=" * 50)
        print("Starting Image to 3D STL Workflow")
        print("=" * 50)
        
        try:
            # Step 1: Generate styled image
            print("\n🎨 Step 1: Generating styled image...")
            image_base64 = self.generate_styled_image(image_path, style)
            print("✅ Step 1 completed: Styled image generated")
            
            # Step 2: Submit 3D generation job
            print("\n🚀 Step 2: Submitting 3D generation job...")
            job_id = self.submit_3d_job(image_base64)
            print("✅ Step 2 completed: Job submitted successfully")
            
            # Step 3: Poll job status
            print("\n⏳ Step 3: Polling job status...")
            print("This may take several minutes depending on the complexity of the 3D model...")
            job_result = self.poll_job_status(job_id, max_wait_time)
            print("✅ Step 3 completed: Job finished successfully")
            
            # Step 4: Download and extract result
            print("\n📥 Step 4: Downloading and extracting result...")
            extract_path = self.download_and_extract_result(job_result)
            print("✅ Step 4 completed: Files downloaded and extracted")
            
            print("\n" + "=" * 50)
            print("🎉 Workflow completed successfully!")
            print(f"📁 All files saved to session directory: {self.session_dir}")
            print(f"📁 STL files location: {extract_path}")
            print("=" * 50)
            
            return self.session_dir
            
        except Exception as e:
            print(f"\nWorkflow failed: {e}")
            raise


def main():
    """Main function with command line interface"""
    parser = argparse.ArgumentParser(description="Image to 3D STL Workflow")
    parser.add_argument("--image_path", type=str, required=True, help="Path to input image")
    parser.add_argument("--style", type=str, default="q_style", 
                       choices=["q_style", "realistic"], help="Style decoration")
    parser.add_argument("--base_output_dir", type=str, default="test_output", help="Base output directory")
    parser.add_argument("--max_wait_time", type=int, default=600, help="Maximum wait time in seconds")
    
    args = parser.parse_args()
    
    # Validate image path
    if not os.path.exists(args.image_path):
        print(f"Error: Image file not found: {args.image_path}")
        return
    
    try:
        # Create workflow instance
        workflow = ImageTo3DWorkflow(base_output_dir=args.base_output_dir)
        
        # Run complete workflow
        result_path = workflow.run_complete_workflow(
            image_path=args.image_path,
            style=args.style,
            max_wait_time=args.max_wait_time
        )
        
        print(f"\nFinal result: {result_path}")
        
    except Exception as e:
        print(f"Workflow execution failed: {e}")
        return 1
    
    return 0


if __name__ == "__main__":
    exit(main())

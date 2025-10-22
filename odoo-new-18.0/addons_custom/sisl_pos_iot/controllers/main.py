# -*- coding: utf-8 -*-
from odoo import fields, models, api, http, tools, release, _
from odoo.http import request, Response
from odoo.models import check_method_name
from odoo.tools.image import image_data_uri
from odoo.tools import misc, config
from odoo.exceptions import ValidationError, UserError
# from werkzeug import secure_filename, exceptions
import datetime
from datetime import date, datetime, time, timedelta
import base64, io, json, pytz, re, urllib, requests, ast
from operator import itemgetter
from collections import defaultdict
import bluetooth
import google.generativeai as genai
from PIL import Image

_csrf = config.get('rest_csrf', False)

import logging
_logger = logging.getLogger(__name__)


class Main(http.Controller):

    def get_json_response(self, status, message, data=None):
        return Response(
            json.dumps({
                "status": status,
                "message": message,
                "data": data
            }),
            content_type='application/json;charset=utf-8',
            status=200
        )

    
    def _get_weight_via_api(self):
        try:
            ## Get weight via API
            _url = "http://119.40.83.98:5000/api/weight/1"
            _headers = {
                "Content-Type": "application/json;charset=UTF-8",
            }
            _payload = {
                "jsonrpc": "2.0",
                "method": "call",
            }
            
            response = requests.get(url=_url, headers=_headers, json=_payload, timeout=10)
            if response.status_code == 200:
                return self.get_json_response(
                    status="Success",
                    message="Weight data retrieved via API.",
                    data=response.json()
                )
            
            try:
                response_data = response.json()
            except:
                response_data = response.text
            return self.get_json_response(status="Error", message=f"Invalid request. HTTP {response.status_code}", data=response_data)
        except Exception as e:
            _logger.error("==> API fallback error: %s", str(e))
            return self.get_json_response(status="Error", message="Invalid request.", data=str(e))

    
    @http.route('/iot/get_weight', type='http', website=False, auth='none', csrf=_csrf, cors='*', methods=['GET'])
    def iot_get_weight(self, **kwargs):
        try:
            ## Parameters
            pos_id = int(kwargs.get('pos_id')) if kwargs.get('pos_id') else False
            if not pos_id:
                return self.get_json_response(status="Error", message="PoS must be configured.", data=None)

            pos = request.env['pos.config'].sudo().browse(pos_id)
            if not pos or not pos.pos_station_id:
                return self.get_json_response(status="Error", message="PoS Station not found.", data=None)
            
            mac_address = pos.pos_station_id.mac_address # ESP32 MAC Address
            port = pos.pos_station_id.port # SPP usually uses port 1
            if not mac_address or not port:
                return self.get_json_response(status="Error", message="PoS Station must be configured.", data=None)
            
            ## Connect to ESP32 Scale via Bluetooth
            sock = bluetooth.BluetoothSocket(bluetooth.RFCOMM)
            sock.connect((mac_address, port))
            _logger.info("==> Connected to ESP32 Scale at %s:%d", mac_address, port)
            
            try:
                while True:
                    data = sock.recv(1024) # Receive up to 1024 bytes
                    if data:
                        weight_str = data.decode("utf-8").strip()
                        _logger.info("==> Raw weight data from ESP32: %s", weight_str)
                        
                        # Parse weight value and unit from the string
                        weight_value = 0.0
                        weight_unit = "kg"
                        
                        try:
                            # Check if the string contains "Weight: X.XX kg" format
                            if "Weight:" in weight_str and "kg" in weight_str:
                                # Extract the numeric part using regex
                                import re
                                # Look for pattern like "Weight: 0.542 kg"
                                match = re.search(r'Weight:\s*([\d.]+)\s*kg', weight_str)
                                if match:
                                    weight_value = float(match.group(1))
                                    weight_unit = "kg"
                                    _logger.info("==> Parsed weight: %s %s", weight_value, weight_unit)
                                else:
                                    # Fallback: try to extract any number from the string
                                    numbers = re.findall(r'[\d.]+', weight_str)
                                    if numbers:
                                        weight_value = float(numbers[0])
                                        _logger.info("==> Extracted weight (fallback): %s", weight_value)
                            else:
                                # If it's just a number, try to parse it directly
                                weight_value = float(weight_str)
                                _logger.info("==> Direct weight parsing: %s", weight_value)
                                
                        except ValueError as parse_error:
                            _logger.warning("==> Could not parse weight from '%s': %s", weight_str, str(parse_error))
                            weight_value = 0.0
                        
                        sock.close()
                        return self.get_json_response(
                            status="Success",
                            message="Weight retrieved successfully.",
                            data={
                                'weight': weight_value, 
                                'unit': weight_unit,
                                'raw_data': weight_str
                            }
                        )
            except KeyboardInterrupt:
                sock.close()
                _logger.error("==> Disconnected to ESP32 Scale")
                return self.get_json_response(
                    status="Error",
                    message="Disconnected to ESP32 Scalee.",
                    data=None
                )
        except Exception as e:
            _logger.error("==> General error in get_weight: %s", str(e))
            return self.get_json_response(
                status="Error", 
                message="Failed to get weight data.", 
                data=str(e)
            )
    
    
    @http.route('/iot/detect_product', type='http', website=False, auth='none', csrf=_csrf, cors='*', methods=['POST','GET'])
    def iot_detect_product(self, **kwargs):
        try:
            image_file = request.httprequest.files.get('image_file') # Get the uploaded file
            if not image_file:
                return self.get_json_response(status="Error", message="Image file is missing.", data=None)

            # ## Detect product via API
            # _url = "https://52.90.173.178/detect"
            # _headers = {}
            # image_file.stream.seek(0) # Move stream pointer to beginning just to be sure
            # _files = {
            #     'image_file': (image_file.filename, image_file.stream, image_file.mimetype)
            # }

            # response = requests.post(url=_url, headers=_headers, files=_files, verify=False)
            # if response.status_code == 200:
            #     return self.get_json_response(
            #         status="Success",
            #         message="Detect product via API.",
            #         data=response.json()
            #     )
            
            # try:
            #     response_data = response.json()
            # except:
            #     response_data = response.text
            # return self.get_json_response(status="Error", message=f"Invalid request. HTTP {response.status_code}", data=response_data)
            
            
            ## Detect product via Gemini API
            image_bytes = image_file.read()
            image_file.seek(0) # Reset pointer
            image = Image.open(io.BytesIO(image_bytes))
            print("==> Received image file:", image)

            ## Parameters
            pos_id = int(kwargs.get('pos_id')) if kwargs.get('pos_id') else False
            if not pos_id:
                return self.get_json_response(status="Error", message="PoS must be configured.", data=None)

            pos = request.env['pos.config'].sudo().browse(pos_id)
            if not pos or not pos.pos_station_id:
                return self.get_json_response(status="Error", message="PoS Station not found.", data=None)
            
            api_key = pos.pos_product_detection_api_key or "AIzaSyDFUSex1-L_o9xWvNsQmhzAdQbMs4oFq-0"
            model = pos.pos_product_detection_model or 'gemini-2.5-flash'
            prompt = pos.pos_product_detection_prompt or """Analyze this image and identify the main object or food item.
            
                        Provide only the GENERAL category name in ONE word or simple phrase.
                        Do NOT include colors, varieties, or descriptive adjectives.

                        Examples:
                        - If you see white rice or brown rice, just say: rice
                        - If you see red apple or green apple, just say: apple
                        - If you see cherry tomato or beefsteak tomato, just say: tomato

                        Just respond with the general category name only, nothing else."""
            genai.configure(api_key=api_key)
            response = genai.GenerativeModel(model).generate_content(
                [prompt, {"mime_type": "image/png", "data": image_bytes}]
            )
            result_text = response.text.strip() if hasattr(response, "text") else "unknown" # Parse the response text
            predicted_class = result_text.replace('*', '').replace('-', '').strip() # Clean up the response - remove any extra formatting
            if predicted_class:
                return self.get_json_response(
                    status="Success",
                    message="Detect product via AI.",
                    data=predicted_class
                )
            
            return self.get_json_response(status="Error", message=f"Invalid request. AI not responding.", data=response)
        except Exception as e:
            _logger.error("==> API fallback error: %s", str(e))
            return self.get_json_response(status="Error", message="Invalid request.", data=str(e))


/** @odoo-module */
import { Dialog } from "@web/core/dialog/dialog"
import { Component, useState, useRef, onMounted, onWillUnmount } from "@odoo/owl";
import { useService } from "@web/core/utils/hooks";
import { _t } from "@web/core/l10n/translation";


export class WebcamDialog extends Component {
    static template = "sisl_pos_iot.WebcamDialog";
    static components = {
        Dialog,
    };
    setup() {
        this.pos = this.env.services.pos;
        this.notification = useService("notification");
        this.state = useState({'image': false, 'cameraError': false, 'loading': false});
        this.video = useRef('video');
        this.image = useRef('image');
        
        // play video
        onMounted(async () => {
            try {
                // Check if mediaDevices is supported
                if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
                    throw new Error('Camera access is not supported in this browser');
                }
                
                this.video.el.srcObject = await navigator.mediaDevices.getUserMedia({ video: true });
                this.video.el.play();
            } catch (error) {
                console.error('Camera access error:', error);
                this.handleCameraError(error);
            }
        })
        
        // stop video
        onWillUnmount(async () => {
            this.stopWebcam();
        })
    }

    handleCameraError(error) {
        let errorMessage = _t("Camera access failed");
        
        if (error.name === 'NotFoundError' || error.name === 'DevicesNotFoundError') {
            errorMessage = _t("No camera found. Please connect a camera and try again.");
        } else if (error.name === 'NotAllowedError' || error.name === 'PermissionDeniedError') {
            errorMessage = _t("Camera access denied. Please allow camera access and try again.");
        } else if (error.name === 'NotSupportedError') {
            errorMessage = _t("Camera is not supported in this browser.");
        } else if (error.name === 'NotReadableError') {
            errorMessage = _t("Camera is already in use by another application.");
        } else if (error.message) {
            errorMessage = error.message;
        }

        this.state.cameraError = errorMessage;
        
        // Show notification
        this.notification.add(errorMessage, {
            type: "danger",
            title: _t("Camera Error"),
        });
    }

    captureImage() {
        let video = this.video.el;
        let image = this.image.el;
        
        // take image
        let canvas = document.createElement('canvas');
        canvas.width = video.videoWidth;
        canvas.height = video.videoHeight;
        canvas.getContext('2d').drawImage(video, 0, 0, canvas.width, canvas.height);
        image.src = canvas.toDataURL('image/png');
        this.state.image = image.src;

        // hide video then show image
        // odoo use bootstrap css
        video.classList.add('d-none');
        image.classList.remove('d-none');
        this._addFlashEffect();
    }

    recaptureImage() {
        this.state.image = false;
        // hide image then show video
        this.video.el.classList.remove('d-none');
        this.image.el.classList.add('d-none');
    }

    stopWebcam(){
        // Check if video element and srcObject exist before stopping
        if (this.video.el && this.video.el.srcObject) {
            this.video.el.srcObject.getTracks().forEach(track => track.stop());
        }
        this.props.close();
    }

    async confirm() {
        try {
            this.state.loading = true;
            if (!this.state.image) {
                console.error('No image captured');
                    this.state.loading = false;
                return;
            }

            // Convert base64 to blob properly
            const base64Data = this.state.image.split(',')[1]; // Remove data:image/png;base64, prefix
            const byteCharacters = atob(base64Data);
            const byteNumbers = new Array(byteCharacters.length);
            for (let i = 0; i < byteCharacters.length; i++) {
                byteNumbers[i] = byteCharacters.charCodeAt(i);
            }
            const byteArray = new Uint8Array(byteNumbers);
            const blob = new Blob([byteArray], { type: 'image/png' });
            
            // Create FormData and append the image as a file
            const formData = new FormData();
            formData.append('image_file', blob, 'captured_image.png');

            console.log('Sending image to AI...', blob.size, 'bytes');

            // Send image to controller
            const pos_id = this.pos.config.id;
            const apiResponse = await fetch(`/iot/detect_product?pos_id=${pos_id}`, {
                method: 'POST',
                body: formData
            });

            const result = await apiResponse.json();
            console.log('API Response:', result);
            
            if (result.status === 'Success' && result.data) {
                const productName = result.data;
                
                // Search for product in POS
                const product = this.findProduct(productName);
                console.log('Found product:', product);
                
                if (product) {
                    // Add product to cart using correct Odoo 18 method
                    await this.pos.addLineToCurrentOrder(
                        { product_id: product },
                        product.needToConfigure()
                    );
                    console.log(`Product "${productName}" added to cart`);
                } else {
                    console.warn(`Product "${productName}" not found in POS`);
                }
            } else {
                console.error('Error detecting product:', result.message);
            }
        } catch (error) {
            console.error('Error processing image:', error);
        } finally {
            this.state.loading = false;
            this.stopWebcam();
        }
    }

    findProduct(productName) {
        // Get all products from POS using the correct Odoo 18 method
        const products = this.pos.models['product.product'].getAll();
        
        // First try exact match (case insensitive)
        let product = products.find(p => 
            p.name && p.name.toLowerCase() === productName.toLowerCase()
        );
        
        if (product) return product;
        
        // Try partial match with product name
        product = products.find(p => 
            p.name && (
                p.name.toLowerCase().includes(productName.toLowerCase()) ||
                productName.toLowerCase().includes(p.name.toLowerCase())
            )
        );
        
        if (product) return product;
        
        // Try matching with display_name if available
        product = products.find(p => 
            p.display_name && (
                p.display_name.toLowerCase().includes(productName.toLowerCase()) ||
                productName.toLowerCase().includes(p.display_name.toLowerCase())
            )
        );
        
        return product;
    }

    async retryCamera() {
        this.state.cameraError = false;
        
        // Wait for the template to re-render and video element to be available
        await new Promise(resolve => setTimeout(resolve, 100));
        
        try {
            // Check if mediaDevices is supported
            if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
                throw new Error('Camera access is not supported in this browser');
            }
            
            // Check if video element is available after template re-render
            if (!this.video.el) {
                throw new Error('Video element is not available');
            }
            
            this.video.el.srcObject = await navigator.mediaDevices.getUserMedia({ video: true });
            this.video.el.play();
        } catch (error) {
            console.error('Camera retry error:', error);
            this.handleCameraError(error);
        }
    }

    _addFlashEffect() {
        this.image.el.classList.add('flash-effect');
        setTimeout(() => {
            this.image.el.classList.remove('flash-effect');
        }, 500);
    }
}

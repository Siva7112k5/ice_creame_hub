// Cart functionality
let cart = [];

// Initialize cart
function initCart() {
    try {
        const savedCart = localStorage.getItem('cart');
        cart = savedCart ? JSON.parse(savedCart) : [];
        if (!Array.isArray(cart)) cart = [];
        console.log('Cart initialized:', cart);
    } catch (e) {
        console.error('Error initializing cart:', e);
        cart = [];
    }
    updateCartCount();
}

// Save cart to localStorage
function saveCart() {
    try {
        localStorage.setItem('cart', JSON.stringify(cart));
        console.log('Cart saved:', cart);
    } catch (e) {
        console.error('Error saving cart:', e);
    }
}

// Update cart count in navbar
function updateCartCount() {
    const cartCount = document.querySelector('.cart-count');
    if (cartCount) {
        const totalItems = cart.reduce((sum, item) => sum + (item.quantity || 0), 0);
        cartCount.textContent = totalItems;
    }
}

// Add to cart function (called from menu.html)
function addToCart(productId, productName, size, price, scoops, image) {
    console.log('Adding to cart:', { productId, productName, size, price, scoops });
    
    // Check if item already exists
    const existingItemIndex = cart.findIndex(item => 
        item.id === productId && item.size === size
    );
    
    if (existingItemIndex >= 0) {
        // Update existing item
        cart[existingItemIndex].quantity += 1;
        console.log('Updated existing item, new quantity:', cart[existingItemIndex].quantity);
    } else {
        // Add new item
        cart.push({
            id: productId,
            name: productName,
            size: size,
            price: price,
            scoops: scoops,
            image: image,
            quantity: 1
        });
        console.log('Added new item to cart');
    }
    
    // Save to localStorage
    saveCart();
    
    // Update cart count
    updateCartCount();
    
    // Show notification
    showNotification('Added to cart! ❄️');
}

// Remove from cart
function removeFromCart(index) {
    if (index >= 0 && index < cart.length) {
        cart.splice(index, 1);
        saveCart();
        updateCartCount();
        showNotification('Item removed from cart');
        
        // If on cart page, re-render
        if (window.location.pathname.includes('cart')) {
            renderCartPage();
        }
    }
}

// Update quantity
function updateQuantity(index, newQuantity) {
    if (index >= 0 && index < cart.length) {
        if (newQuantity <= 0) {
            removeFromCart(index);
        } else {
            cart[index].quantity = newQuantity;
            saveCart();
            updateCartCount();
            
            // If on cart page, re-render
            if (window.location.pathname.includes('cart')) {
                renderCartPage();
            }
        }
    }
}

// Clear cart
function clearCart() {
    cart = [];
    saveCart();
    updateCartCount();
}

// Show notification
function showNotification(message, type = 'success') {
    // Remove any existing notifications
    const existingNotifications = document.querySelectorAll('.notification');
    existingNotifications.forEach(n => n.remove());
    
    const notification = document.createElement('div');
    notification.className = `notification ${type}`;
    notification.innerHTML = `<i class="fas fa-${type === 'success' ? 'check-circle' : 'exclamation-circle'}"></i> ${message}`;
    
    // Style the notification
    notification.style.cssText = `
        position: fixed;
        top: 100px;
        right: 20px;
        background: ${type === 'success' ? 'linear-gradient(135deg, #3498DB, #00D2FF)' : '#E74C3C'};
        color: white;
        padding: 1rem 2rem;
        border-radius: 50px;
        box-shadow: 0 10px 30px rgba(52,152,219,0.3);
        animation: slideInRight 0.3s ease;
        z-index: 10000;
        font-weight: 500;
        display: flex;
        align-items: center;
        gap: 0.5rem;
    `;
    
    document.body.appendChild(notification);
    
    // Auto remove after 3 seconds
    setTimeout(() => {
        if (notification.parentNode) {
            notification.style.animation = 'slideOutRight 0.3s ease';
            setTimeout(() => {
                if (notification.parentNode) {
                    notification.remove();
                }
            }, 300);
        }
    }, 3000);
}

// Initialize on page load
document.addEventListener('DOMContentLoaded', function() {
    initCart();
});

// Add animations
const style = document.createElement('style');
style.textContent = `
    @keyframes slideInRight {
        from {
            transform: translateX(100%);
            opacity: 0;
        }
        to {
            transform: translateX(0);
            opacity: 1;
        }
    }
    
    @keyframes slideOutRight {
        from {
            transform: translateX(0);
            opacity: 1;
        }
        to {
            transform: translateX(100%);
            opacity: 0;
        }
    }
`;
document.head.appendChild(style);
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
from sklearn.datasets import fetch_openml
import os
import math

class Layer:
    def __init__(self):
        self.x=None
        self.output=None
        
    # Computes the output of a layer for a given input
    def forward(self,x):
        raise NotImplementedError
    
    # Computes the gradient of the loss with respect to the input
    def backward(self,output_error,learning_rate):
        raise NotImplementedError


class Activation(Layer):
    def __init__(self,activation_func,activation_derivative):
        self.activation=activation_func
        self.derivative=activation_derivative
        
    def forward(self, x):
        self.x=x
        return self.activation(self.x)
    
    def backward(self,output_error,learning_rate):
        pass
    

class RELU(Layer):
    def forward(self, x):
        self.input=x
        return np.maximum(0,x)
    
    def backward(self,output_error,learning_rate):
        # Derivative of ReLU: 1 for x > 0, else 0
        relu_gradient=self.input >0
        return output_error*relu_gradient

class Linear(Layer):
    def __init__(self,input_size,output_size):
        # We initialize weights and biases here
        # Kaiming Initialization: Good for ReLU layers
        #Standarad Deviation of (2/input_size)^1/2
        self.weights=np.random.randn(input_size,output_size)* math.sqrt(2/input_size)
        self.bias=np.zeros((1,output_size))
        
    def forward(self,x):
        #Z=X.w + b
        self.input=x
        self.output= self.input @ self.weights  + self.bias
        return self.output
    
    
    def backward(self,output_error,learning_rate):
        #output_error is the gradient from the layer above
        # 1. Calculate Gradients (local)
        # dL/dW = X.T * output_error
        #weights_error is the gradient for the weights.
        weights_error=self.input.T @ output_error
        
        # dL/db = output_error
        bias_error= np.sum(output_error, axis=0,keepdims=True)
        
        #calcilating global gradient for the weights
        input_error=output_error @ self.weights.T
        
        # 2. Update Parameters (The SGD Algorithm)
        self.weights-=learning_rate * weights_error
        self.bias-=learning_rate * bias_error
        
        #input_error is the gradient for the inputs (passed to the layer below)
        return input_error


class NeuralNetwork:
    def __init__(self):
        self.layers=[]
        self.loss=None
        self.loss_derivative=None
        self.history = []
        
    def add(self,layer):
        self.layers.append(layer)
        
    def set_loss(self,loss,loss_derivative):
        self.loss=loss
        self.loss_derivative=loss_derivative
    
    # Predict output for given input 
    def predict(self,x):
        # Logic: Pass input through every layer in the list
        for layer in self.layers:
            x=layer.forward(x)
        return x

    #train
    def train(self,x_train,y_train,epochs,learning_rate):
        # Logic: Loop through epochs, do forward and backward passes
        for step in range(epochs):
            error=0
            for x,y in zip(x_train,y_train):
                # Forward pass (reshaping x to be a 2D row vector)
                output=self.predict(x.reshape(1,-1))

                #calculate error
                error+=self.loss(y.reshape(1,-1),output)

                #backward pass
                gradient=self.loss_derivative(y.reshape(1,-1),output)
                for layer in reversed(self.layers):
                    gradient=layer.backward(gradient,learning_rate)
                    
            error /= len(x_train)
            self.history.append(error) # <--- Save the loss here
            print(f"Step {step + 1}/{epochs}, Error: {error:.6f}")

    
    def save_weights(self, file_path="model_weights.npz"):
        weights_dict = {}
        for i, layer in enumerate(self.layers):
            if isinstance(layer, Linear):
                weights_dict[f"W{i}"] = layer.weights
                weights_dict[f"b{i}"] = layer.bias
        np.savez(file_path, **weights_dict)
        print(f"Weights saved to {file_path}")

    def load_weights(self, file_path="weights/mnist_weights.npz"):
        if os.path.exists(file_path):
            data = np.load(file_path)
            for i, layer in enumerate(self.layers):
                if isinstance(layer, Linear):
                    layer.weights = data[f"W{i}"]
                    layer.bias = data[f"b{i}"]
            print(f"Weights loaded from {file_path}")
            return True
        return False


def mse(y_true, y_pred):
        return np.mean(np.power(y_true - y_pred, 2))

def mse_derivative(y_true, y_pred):
        return 2 * (y_pred - y_true) / y_true.size


def calculate_accuracy(network, x_test, y_test):
    correct = 0

    for x, y in zip(x_test, y_test):
       
        prediction = network.predict(x.reshape(1, -1))
        if np.argmax(prediction) == np.argmax(y):
            correct += 1
    return correct  /len(x_test)



def get_mnist():
    file_path="weights/mnist_data.npz"
    
    if os.path.exists(file_path):
        print(f'Fetching data from the local file')
        data=np.load(file_path)
        return data['x_train'],data['y_train'],data['x_test'],data['y_test']

    #If not available locally
    print("Fetching MNIST data (this may take a minute)...")
    # Load data from https://www.openml.org/d/554
    mnist = fetch_openml('mnist_784', version=1, as_frame=False)
    X, y = mnist["data"], mnist["target"].astype(int)
    
    # Normalization (0-255 -> 0-1)
    X = X / 255.0
    
    # Split into Train/Test
    x_train, x_test = X[:60000], X[60000:]
    y_train_raw, y_test_raw = y[:60000], y[60000:]
    
    # One-Hot Encoding
    #creates identity matrix
    y_train = np.eye(10)[y_train_raw]
    y_test = np.eye(10)[y_test_raw]
    
    print("Saving data locally:")
    np.savez_compressed(file=file_path,x_train=x_train,y_train=y_train,x_test=x_test,y_test=y_test)
    
    return x_train, y_train, x_test, y_test

x_train, y_train, x_test, y_test = get_mnist()
print("Data ready! x shape", x_train[0].shape)
print("Data ready! x test shape", x_test[0].shape)
print("Data ready! y shape", y_train[0].shape)


def plot_seaborn_dashboard(network, x_test, y_test):
    import seaborn as sns
    sns.set_theme(style="whitegrid") # Apply seaborn styling
    
    # 1. Prepare Data for Confusion Matrix
    all_preds = []
    all_true = []
    for x, y in zip(x_test[:1000], y_test[:1000]): # Test on 1000 samples for speed
        pred = np.argmax(network.predict(x.reshape(1, -1)))
        true = np.argmax(y)
        all_preds.append(pred)
        all_true.append(true)
    
    # Create the figure
    fig = plt.figure(figsize=(16, 6))
    
    # --- Plot 1: The Loss Curve ---
    plt.subplot(1, 2, 1)
    sns.lineplot(x=range(len(network.history)), y=network.history, marker='o', color='royalblue')
    plt.title("Training Loss", fontsize=15)
    plt.xlabel("Epochs")
    plt.ylabel("MSE Error")

    # --- Plot 2: Confusion Matrix ---
    plt.subplot(1, 2, 2)
    from sklearn.metrics import confusion_matrix
    cm = confusion_matrix(all_true, all_preds)
    
    sns.heatmap(cm, annot=True, fmt='d', cmap='Blues', cbar=False)
    plt.title("Confusion Matrix (Where are the errors?)", fontsize=15)
    plt.xlabel("Predicted Label")
    plt.ylabel("True Label")

    plt.tight_layout()
    plt.show()


# # 1. Initialize Network
# net = NeuralNetwork()
# net.add(Linear(784,128))
# net.add(RELU())
# net.add(Linear(128,10))

# #2. Setup loss
# net.set_loss(mse,mse_derivative)

# # 2. Try to load existing weights
# weights_file = "weights/mnist_weights.npz"
# if not net.load_weights(weights_file):
#     print("No saved weights found. Starting full training...")
#     # 3. Train on ALL 60,000 images
#     # We use a lower learning rate (0.01) for the full dataset to keep training stable
#     net.train(x_train, y_train, epochs=10, learning_rate=0.01)
#     net.save_weights(weights_file)
# else:
#     print("Skipping training. Model is ready for predictions!")


# print("\n--- Sample Predictions ---")
# for  i,(x,label) in enumerate(zip(x_test[:500],y_test[:500])):
#     x=x.reshape(1,-1)
#     output=net.predict(x=x)
#     actual_digit=np.argmax(label)
#     predicted_digit=np.argmax(output)
#     status = "✅" if predicted_digit == actual_digit else "❌"
#     print(f"Sample {i+1}: Predicted: {predicted_digit}, Actual: {actual_digit} {status}")

# # 4. Final Evaluation
# acc = calculate_accuracy(net, x_test, y_test)
# print(f"Final Test Accuracy: {acc * 100}")
# plot_seaborn_dashboard(net, x_test, y_test)



# Function to load trained model
def load_trained_model(weights_path="weights/mnist_weights.npz"):
    """Load the pre-trained MNIST model"""
    net = NeuralNetwork()
    net.add(Linear(784, 128))
    net.add(RELU())
    net.add(Linear(128, 10))
    net.set_loss(mse, mse_derivative)
    
    if net.load_weights(weights_path):
        return net
    else:
        raise FileNotFoundError(f"Model weights not found at {weights_path}")
# num=np.asarray(x_train[1]).reshape(28,28)
# plt.imshow(num,cmap='gray',interpolation="None")
# plt.show()
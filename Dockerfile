# Use the official Microsoft Azure Functions image for Python 3.12
FROM mcr.microsoft.com/azure-functions/python:4-python3.12

# Set the working directory in the container
ENV AZURE_FUNCTIONS_ENVIRONMENT Development
WORKDIR /home/site/wwwroot

# Copy the requirements file first and install dependencies
# This caches the libraries, so it's faster to rebuild
COPY requirements.txt .
RUN pip install -r requirements.txt

# Copy the rest of your function app code
COPY . .
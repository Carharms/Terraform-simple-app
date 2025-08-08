# Configure Docker provider
terraform {
  required_providers {
    docker = {
      source  = "kreuzwerker/docker"
      version = "~> 3.0"
    }
  }
}

provider "docker" {}

# Create custom bridge network
resource "docker_network" "webapp_network" {
  name = "webapp-network"
  driver = "bridge"
  ipam_config {
    subnet = var.network_subnet
  }
}

# Build web server image
resource "docker_image" "web_server" {
  name = "webapp-webserver"
  build {
    context = "./docker/webserver"
    dockerfile = "Dockerfile"
  }
}

# Build load balancer image
resource "docker_image" "load_balancer" {
  name = "webapp-loadbalancer"
  build {
    context = "./docker/loadbalancer"
    dockerfile = "Dockerfile"
  }
}

# Web server container 1
resource "docker_container" "web1" {
  name  = "web1"
  image = docker_image.web_server.image_id
  
  networks_advanced {
    name = docker_network.webapp_network.name
  }
  
  ports {
    internal = 22
    external = 2201
  }
  
  ports {
    internal = 80
    external = 8081
  }
  
  restart = "unless-stopped"
}

# Web server container 2
resource "docker_container" "web2" {
  name  = "web2"
  image = docker_image.web_server.image_id
  
  networks_advanced {
    name = docker_network.webapp_network.name
  }
  
  ports {
    internal = 22
    external = 2202
  }
  
  ports {
    internal = 80
    external = 8082
  }
  
  restart = "unless-stopped"
}

# Load balancer container
resource "docker_container" "loadbalancer" {
  name  = "loadbalancer"
  image = docker_image.load_balancer.image_id
  
  networks_advanced {
    name = docker_network.webapp_network.name
  }
  
  ports {
    internal = 80
    external = 80
  }
  ports {
  internal = 22
  external = 2203
  }
  
  restart = "unless-stopped"
  
  depends_on = [
    docker_container.web1,
    docker_container.web2
  ]
}
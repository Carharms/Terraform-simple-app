output "web1_ip" {
  description = "IP address of web1 container"
  value       = docker_container.web1.network_data[0].ip_address
}

output "web2_ip" {
  description = "IP address of web2 container"
  value       = docker_container.web2.network_data[0].ip_address
}

output "loadbalancer_ip" {
  description = "IP address of loadbalancer container"
  value       = docker_container.loadbalancer.network_data[0].ip_address
}

output "web1_ssh_port" {
  description = "SSH port for web1"
  value       = var.ssh_port_web1
}

output "web2_ssh_port" {
  description = "SSH port for web2"
  value       = var.ssh_port_web2
}

output "webapp_url" {
  description = "URL to access the web application"
  value       = "http://localhost:${var.load_balancer_port}"
}
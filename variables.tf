variable "network_subnet" {
  description = "Subnet for webapp network"
  type        = string
  default     = "172.20.0.0/16"
}

variable "ssh_port_web1" {
  description = "SSH port for web1 container"
  type        = number
  default     = 2201
}

variable "ssh_port_web2" {
  description = "SSH port for web2 container"
  type        = number
  default     = 2202
}

variable "load_balancer_port" {
  description = "Load balancer external port"
  type        = number
  default     = 80
}
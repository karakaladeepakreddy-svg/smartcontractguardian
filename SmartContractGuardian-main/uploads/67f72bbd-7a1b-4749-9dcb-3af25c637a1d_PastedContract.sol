// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;
contract TwoStepRegistry { address public owner; address public pendingOwner; function nominateOwner(address next) external { require(msg.sender == owner); pendingOwner = next; } function acceptOwnership() external { require(msg.sender == pendingOwner); owner = msg.sender; pendingOwner = address(0); } }
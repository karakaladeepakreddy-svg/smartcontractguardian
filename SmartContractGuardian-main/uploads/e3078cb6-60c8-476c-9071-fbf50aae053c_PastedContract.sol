// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

contract UnprotectedDestruction {
    address public owner;

    constructor() payable {
        owner = msg.sender;
    }

    function destroy() external {
        selfdestruct(payable(msg.sender));
    }

    receive() external payable {}
}